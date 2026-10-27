"""Almacenamiento de archivos: puerto y disco local (intercambiable por S3)."""

import io
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Protocol

import anyio
from PIL import Image, UnidentifiedImageError

from app.core.config import LADO_MAXIMO_FOTO, MAX_BYTES_FOTO
from app.core.errores import ValidacionError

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
