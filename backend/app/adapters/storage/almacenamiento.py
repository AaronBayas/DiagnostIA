"""Almacenamiento de archivos: puerto, disco local y base de datos en la nube (Neon)."""

import io
import uuid
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from typing import Protocol

import anyio
from PIL import Image, UnidentifiedImageError
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import LADO_MAXIMO_FOTO, MAX_BYTES_FOTO
from app.core.errores import ValidacionError
from app.domain.enums import EstadoRegistro
from app.models.tra_archivos_almacenamiento import ArchivoAlmacenamiento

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
    """Almacenamiento de archivos en PostgreSQL (Neon en la nube), accesible desde cualquier dispositivo."""

    def __init__(
        self,
        fabrica: async_sessionmaker[AsyncSession] | Callable[[], AsyncSession],
        disco_fallback: DiscoLocal | None = None,
    ) -> None:
        self._fabrica = fabrica
        self._disco = disco_fallback

    async def guardar(self, carpeta: str, contenido: bytes, extension: str) -> str:
        clave = f"{carpeta}/{uuid.uuid4().hex}.{extension}"
        tipo = detectar_tipo(contenido)
        mime = tipo[0] if tipo else "application/octet-stream"

        async with self._fabrica() as sesion:
            archivo = ArchivoAlmacenamiento(
                arc_clave=clave,
                arc_contenido=contenido,
                arc_tamano_bytes=len(contenido),
                arc_tipo_mime=mime,
            )
            sesion.add(archivo)
            await sesion.commit()

        # Guardar tambien una copia en disco como cache local si esta disponible
        if self._disco is not None:
            try:
                ruta = self._disco._ruta(clave)
                await anyio.Path(ruta.parent).mkdir(parents=True, exist_ok=True)
                await anyio.Path(ruta).write_bytes(contenido)
            except Exception:
                pass

        return clave

    async def leer(self, clave: str) -> bytes:
        # 1. Buscar en la base de datos de Neon (nube)
        async with self._fabrica() as sesion:
            res = await sesion.execute(
                select(ArchivoAlmacenamiento.arc_contenido)
                .where(ArchivoAlmacenamiento.arc_clave == clave)
                .where(ArchivoAlmacenamiento.arc_estado == EstadoRegistro.ACTIVO)
            )
            contenido = res.scalar_one_or_none()
            if contenido is not None:
                return bytes(contenido)

        # 2. Si no esta en la base todavia, buscar en el disco local y auto-sincronizar a Neon
        if self._disco is not None:
            try:
                contenido_disco = await self._disco.leer(clave)
                try:
                    tipo = detectar_tipo(contenido_disco)
                    mime = tipo[0] if tipo else "application/octet-stream"
                    async with self._fabrica() as sesion:
                        sesion.add(
                            ArchivoAlmacenamiento(
                                arc_clave=clave,
                                arc_contenido=contenido_disco,
                                arc_tamano_bytes=len(contenido_disco),
                                arc_tipo_mime=mime,
                            )
                        )
                        await sesion.commit()
                except Exception:
                    pass
                return contenido_disco
            except FileNotFoundError:
                pass

        raise FileNotFoundError(clave)

    async def mover(self, clave: str, carpeta: str) -> str:
        nueva = f"{carpeta}/{Path(clave).name}"
        async with self._fabrica() as sesion:
            await sesion.execute(
                update(ArchivoAlmacenamiento)
                .where(ArchivoAlmacenamiento.arc_clave == clave)
                .values(arc_clave=nueva)
            )
            await sesion.commit()

        if self._disco is not None:
            try:
                if await self._disco.existe(clave):
                    await self._disco.mover(clave, carpeta)
            except Exception:
                pass

        return nueva

    async def existe(self, clave: str) -> bool:
        async with self._fabrica() as sesion:
            res = await sesion.execute(
                select(1)
                .where(ArchivoAlmacenamiento.arc_clave == clave)
                .where(ArchivoAlmacenamiento.arc_estado == EstadoRegistro.ACTIVO)
            )
            if res.scalar_one_or_none() is not None:
                return True

        if self._disco is not None:
            return await self._disco.existe(clave)
        return False

    async def eliminar_antiguos(self, carpeta: str, antiguedad: timedelta) -> int:
        limite = datetime.now() - antiguedad
        async with self._fabrica() as sesion:
            res = await sesion.execute(
                delete(ArchivoAlmacenamiento)
                .where(ArchivoAlmacenamiento.arc_clave.like(f"{carpeta}/%"))
                .where(ArchivoAlmacenamiento.arc_fecha_creacion < limite)
            )
            await sesion.commit()
            eliminados = res.rowcount or 0

        if self._disco is not None:
            await self._disco.eliminar_antiguos(carpeta, antiguedad)

        return eliminados

    async def sincronizar_desde_disco(self, raiz: str | Path) -> int:
        """Sube a la base de datos en Neon todos los archivos locales existentes en raiz."""
        directorio = Path(raiz)
        if not directorio.is_dir():
            return 0
        subidos = 0
        for archivo in directorio.rglob("*"):
            if not archivo.is_file():
                continue
            clave = str(archivo.relative_to(directorio)).replace("\\", "/")
            try:
                async with self._fabrica() as sesion:
                    res = await sesion.execute(
                        select(1).where(ArchivoAlmacenamiento.arc_clave == clave)
                    )
                    if res.scalar_one_or_none() is not None:
                        continue

                    contenido = archivo.read_bytes()
                    tipo = detectar_tipo(contenido)
                    mime = tipo[0] if tipo else "application/octet-stream"
                    sesion.add(
                        ArchivoAlmacenamiento(
                            arc_clave=clave,
                            arc_contenido=contenido,
                            arc_tamano_bytes=len(contenido),
                            arc_tipo_mime=mime,
                        )
                    )
                    await sesion.commit()
                subidos += 1
            except Exception:
                pass
        return subidos
