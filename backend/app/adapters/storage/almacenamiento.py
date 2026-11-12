"""Almacenamiento de archivos: puerto, disco local y base de datos en la nube (Neon)."""

import io
import uuid
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Protocol, cast

import anyio
from PIL import Image, UnidentifiedImageError
from sqlalchemy import CursorResult, delete, select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import LADO_MAXIMO_FOTO, MAX_BYTES_FOTO
from app.core.errores import ValidacionError
from app.core.registro import obtener_logger
from app.core.reloj import ahora
from app.domain.enums import EstadoRegistro
from app.models.tra_archivos_almacenamiento import ArchivoAlmacenamiento

_log = obtener_logger("almacenamiento")

FIRMAS = {
    b"\xff\xd8\xff": ("image/jpeg", "jpg"),
    b"\x89PNG\r\n\x1a\n": ("image/png", "png"),
}


def detectar_tipo(contenido: bytes) -> tuple[str, str] | None:
    """Verifica el tipo real por la firma del archivo (RNF-06)."""
    for firma, tipo in FIRMAS.items():
        if contenido.startswith(firma):
            return tipo
    if contenido[:4] == b"RIFF" and contenido[8:12] == b"WEBP":
        return ("image/webp", "webp")
    return None


def preparar_imagen(contenido: bytes) -> tuple[bytes, str, str]:
    """Valida tamano y tipo, y comprime a 1920 px de lado maximo (RN-11)."""
    if not contenido or len(contenido) > MAX_BYTES_FOTO:
        raise ValidacionError("La foto debe pesar como máximo 8 MB.", "FOTO_TAMANO", "archivo")
    tipo = detectar_tipo(contenido)
    if tipo is None:
        raise ValidacionError("Usa una foto JPG, PNG o WEBP.", "FOTO_TIPO", "archivo")
    mime, extension = tipo
    try:
        with Image.open(io.BytesIO(contenido)) as imagen:
            if max(imagen.size) <= LADO_MAXIMO_FOTO:
                return contenido, mime, extension
            imagen.thumbnail((LADO_MAXIMO_FOTO, LADO_MAXIMO_FOTO))
            salida = io.BytesIO()
            formato = {"image/jpeg": "JPEG", "image/png": "PNG", "image/webp": "WEBP"}[mime]
            (imagen.convert("RGB") if formato == "JPEG" else imagen).save(salida, format=formato, quality=85)
            return salida.getvalue(), mime, extension
    except (UnidentifiedImageError, OSError) as error:
        raise ValidacionError("No pudimos leer la foto. Toma otra.", "FOTO_INVALIDA", "archivo") from error


class Almacenamiento(Protocol):
    async def guardar(self, carpeta: str, contenido: bytes, extension: str) -> str: ...
    async def leer(self, clave: str) -> bytes: ...
    async def mover(self, clave: str, carpeta: str) -> str: ...
    async def existe(self, clave: str) -> bool: ...
    async def eliminar_antiguos(self, carpeta: str, antiguedad: timedelta) -> int: ...


class DiscoLocal:
    def __init__(self, raiz: str) -> None:
        self._raiz = Path(raiz).resolve()

    def _ruta(self, clave: str) -> Path:
        ruta = (self._raiz / clave).resolve()
        if self._raiz not in ruta.parents:
            raise ValidacionError("Clave de archivo no válida.", "ARCHIVO_INVALIDO")
        return ruta

    async def guardar(self, carpeta: str, contenido: bytes, extension: str) -> str:
        clave = f"{carpeta}/{uuid.uuid4().hex}.{extension}"
        ruta = self._ruta(clave)
        await anyio.Path(ruta.parent).mkdir(parents=True, exist_ok=True)
        await anyio.Path(ruta).write_bytes(contenido)
        return clave

    async def leer(self, clave: str) -> bytes:
        return await anyio.Path(self._ruta(clave)).read_bytes()

    async def escribir(self, clave: str, contenido: bytes) -> None:
        """Escribe con una clave ya generada (la copia local de AlmacenamientoBD)."""
        ruta = self._ruta(clave)
        await anyio.Path(ruta.parent).mkdir(parents=True, exist_ok=True)
        await anyio.Path(ruta).write_bytes(contenido)

    async def existe(self, clave: str) -> bool:
        return await anyio.Path(self._ruta(clave)).is_file()

    async def mover(self, clave: str, carpeta: str) -> str:
        nueva = f"{carpeta}/{Path(clave).name}"
        destino = self._ruta(nueva)
        await anyio.Path(destino.parent).mkdir(parents=True, exist_ok=True)
        await anyio.Path(self._ruta(clave)).rename(destino)
        return nueva

    async def eliminar_antiguos(self, carpeta: str, antiguedad: timedelta) -> int:
        directorio = anyio.Path(self._raiz / carpeta)
        if not await directorio.is_dir():
            return 0
        limite = (datetime.now() - antiguedad).timestamp()
        eliminados = 0
        async for archivo in directorio.iterdir():
            if (await archivo.stat()).st_mtime < limite:
                await archivo.unlink(missing_ok=True)
                eliminados += 1
        return eliminados


class AlmacenamientoBD:
    """Archivos en PostgreSQL (Neon), visibles desde cualquier equipo; el disco local queda como copia.

    Un fallo de la copia local o de la subida desde el disco no interrumpe la operacion, pero queda en el log:
    si una foto no aparece en otro equipo, el motivo esta registrado.
    """

    def __init__(
        self,
        fabrica: async_sessionmaker[AsyncSession] | Callable[[], AsyncSession],
        disco_fallback: DiscoLocal | None = None,
    ) -> None:
        self._fabrica = fabrica
        self._disco = disco_fallback

    async def _registrar(self, clave: str, contenido: bytes) -> None:
        tipo = detectar_tipo(contenido)
        async with self._fabrica() as sesion:
            sesion.add(
                ArchivoAlmacenamiento(
                    arc_clave=clave,
                    arc_contenido=contenido,
                    arc_tamano_bytes=len(contenido),
                    arc_tipo_mime=tipo[0] if tipo else "application/octet-stream",
                )
            )
            await sesion.commit()

    async def _copiar_a_disco(self, clave: str, contenido: bytes) -> None:
        if self._disco is None:
            return
        try:
            await self._disco.escribir(clave, contenido)
        except OSError:
            _log.warning("No se pudo guardar la copia local de %s", clave, exc_info=True)

    async def guardar(self, carpeta: str, contenido: bytes, extension: str) -> str:
        clave = f"{carpeta}/{uuid.uuid4().hex}.{extension}"
        await self._registrar(clave, contenido)
        await self._copiar_a_disco(clave, contenido)
        return clave

    async def leer(self, clave: str) -> bytes:
        async with self._fabrica() as sesion:
            contenido = (
                await sesion.execute(
                    select(ArchivoAlmacenamiento.arc_contenido)
                    .where(ArchivoAlmacenamiento.arc_clave == clave)
                    .where(ArchivoAlmacenamiento.arc_estado == EstadoRegistro.ACTIVO)
                )
            ).scalar_one_or_none()
        if contenido is not None:
            return bytes(contenido)
        if self._disco is None:
            raise FileNotFoundError(clave)
        # Archivo anterior a la migracion 0005 o guardado sin conexion: se lee del disco y se sube a la base
        contenido_disco = await self._disco.leer(clave)
        try:
            await self._registrar(clave, contenido_disco)
        except SQLAlchemyError:
            _log.warning("No se pudo subir %s a la base; se sirve desde el disco", clave, exc_info=True)
        return contenido_disco

    async def mover(self, clave: str, carpeta: str) -> str:
        nueva = f"{carpeta}/{Path(clave).name}"
        async with self._fabrica() as sesion:
            await sesion.execute(
                update(ArchivoAlmacenamiento)
                .where(ArchivoAlmacenamiento.arc_clave == clave)
                .values(arc_clave=nueva)
            )
            await sesion.commit()
        if self._disco is not None and await self._disco.existe(clave):
            try:
                await self._disco.mover(clave, carpeta)
            except OSError:
                _log.warning("No se pudo mover la copia local de %s", clave, exc_info=True)
        return nueva

    async def existe(self, clave: str) -> bool:
        async with self._fabrica() as sesion:
            encontrado = (
                await sesion.execute(
                    select(1)
                    .where(ArchivoAlmacenamiento.arc_clave == clave)
                    .where(ArchivoAlmacenamiento.arc_estado == EstadoRegistro.ACTIVO)
                )
            ).scalar_one_or_none()
        if encontrado is not None:
            return True
        return self._disco is not None and await self._disco.existe(clave)

    async def eliminar_antiguos(self, carpeta: str, antiguedad: timedelta) -> int:
        async with self._fabrica() as sesion:
            resultado = cast(
                CursorResult[Any],
                await sesion.execute(
                    delete(ArchivoAlmacenamiento)
                    .where(ArchivoAlmacenamiento.arc_clave.like(f"{carpeta}/%"))
                    .where(ArchivoAlmacenamiento.arc_fecha_creacion < ahora() - antiguedad)
                ),
            )
            await sesion.commit()
        if self._disco is not None:
            await self._disco.eliminar_antiguos(carpeta, antiguedad)
        return resultado.rowcount or 0

    async def sincronizar_desde_disco(self, raiz: str | Path) -> int:
        """Sube a la base los archivos del disco que aun no esten en ella. Devuelve cuantos subio."""
        directorio = Path(raiz)
        if not await anyio.Path(directorio).is_dir():
            return 0
        # Recorrer el arbol es bloqueante: se hace en un hilo para no detener la API
        archivos = await anyio.to_thread.run_sync(lambda: [a for a in directorio.rglob("*") if a.is_file()])
        async with self._fabrica() as sesion:
            existentes = set((await sesion.execute(select(ArchivoAlmacenamiento.arc_clave))).scalars())
        subidos = 0
        for archivo in archivos:
            clave = archivo.relative_to(directorio).as_posix()
            if clave in existentes:
                continue
            try:
                await self._registrar(clave, await anyio.Path(archivo).read_bytes())
            except (OSError, SQLAlchemyError):
                _log.warning("No se pudo subir %s a la base", clave, exc_info=True)
                continue
            subidos += 1
        return subidos
