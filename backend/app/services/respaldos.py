"""Respaldo de toda la base (fotos incluidas) con pg_dump, verificado con pg_restore.

La clave viaja solo en el entorno del proceso: nunca en el comando, el registro ni los mensajes de error.
"""

import asyncio
import os
import time
from collections.abc import Awaitable, Callable
from datetime import datetime
from pathlib import Path

from sqlalchemy.engine import make_url

from app.core.config import MINUTOS_MAXIMOS_RESPALDO, RESPALDOS_CONSERVADOS
from app.core.registro import obtener_logger
from app.core.reloj import a_local
from app.domain.respaldo import fecha_de_nombre, nombre_respaldo

_log = obtener_logger("respaldos")
_PARCIAL = ".parcial"
_OPCIONES_URL = {"sslmode": "PGSSLMODE", "channel_binding": "PGCHANNELBINDING", "options": "PGOPTIONS"}

Ejecutor = Callable[[list[str], dict[str, str]], Awaitable[tuple[int, str]]]


class ErrorRespaldo(Exception):
    """El respaldo no se pudo crear o no se pudo leer."""


def entorno_pg(database_url: str) -> dict[str, str]:
    url = make_url(database_url)
    entorno = {
        "PGHOST": url.host or "",
        "PGPORT": str(url.port or 5432),
        "PGUSER": url.username or "",
        "PGPASSWORD": url.password or "",
        "PGDATABASE": url.database or "",
        "PGCONNECT_TIMEOUT": "30",
    }
    for opcion, variable in _OPCIONES_URL.items():
        valor = url.query.get(opcion)
        if isinstance(valor, str):
            entorno[variable] = valor
    return entorno


async def ejecutar_proceso(comando: list[str], entorno: dict[str, str]) -> tuple[int, str]:
    proceso = await asyncio.create_subprocess_exec(
        *comando,
        env={**os.environ, **entorno},
        stdout=asyncio.subprocess.DEVNULL,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        async with asyncio.timeout(MINUTOS_MAXIMOS_RESPALDO * 60):
            _, error = await proceso.communicate()
    except TimeoutError:
        return 1, f"superó {MINUTOS_MAXIMOS_RESPALDO} minutos"
    finally:
        if proceso.returncode is None:
            proceso.kill()
            await proceso.wait()
    return proceso.returncode or 0, error.decode(errors="replace")


class RespaldosServicio:
    def __init__(self, ruta: Path, database_url: str, ejecutar: Ejecutor = ejecutar_proceso) -> None:
        self.ruta = ruta
        self._entorno = entorno_pg(database_url)
        self._ejecutar = ejecutar

    def _guardados(self) -> list[tuple[datetime, Path]]:
        """Solo los respaldos propios, del mas antiguo al mas reciente."""
        encontrados = ((fecha_de_nombre(f.name), f) for f in self.ruta.glob("*.dump"))
        return sorted((fecha, f) for fecha, f in encontrados if fecha is not None)

    def ultimo(self) -> datetime | None:
        guardados = self._guardados()
        return guardados[-1][0] if guardados else None

    async def crear(self, momento: datetime) -> Path:
        destino = self.ruta / nombre_respaldo(momento)
        parcial = destino.with_name(destino.name + _PARCIAL)
        try:
            self.ruta.mkdir(parents=True, exist_ok=True)
            self._limpiar_abandonados()
            await self._correr(
                ["pg_dump", "--format=custom", "--no-owner", "--no-acl", "--no-password", f"--file={parcial}"]
            )
            if not parcial.exists() or parcial.stat().st_size == 0:
                raise ErrorRespaldo("el archivo quedó vacío")
            # Recorre el archivo completo: detecta copias truncadas o danadas sin tocar ninguna base
            await self._correr(["pg_restore", f"--file={os.devnull}", str(parcial)])
            parcial.chmod(0o600)
            parcial.replace(destino)
        except (ErrorRespaldo, OSError) as error:
            motivo = self._sin_clave(str(error))
            self._anotar(momento, f"FALLO {motivo}")
            raise ErrorRespaldo(motivo) from None
        finally:
            parcial.unlink(missing_ok=True)
        megas = destino.stat().st_size / 1_048_576
        self._anotar(momento, f"CORRECTO {destino.name} {megas:.2f} MB")
        self._rotar()
        return destino

    async def _correr(self, comando: list[str]) -> None:
        codigo, detalle = await self._ejecutar(comando, self._entorno)
        if codigo != 0:
            raise ErrorRespaldo(f"{comando[0]}: {detalle.strip()[:500] or f'código {codigo}'}")

    def _sin_clave(self, texto: str) -> str:
        clave = self._entorno["PGPASSWORD"]
        return " ".join((texto.replace(clave, "***") if clave else texto).split())

    def _anotar(self, momento: datetime, linea: str) -> None:
        _log.info("Respaldo: %s", linea)
        try:
            with (self.ruta / "registro.log").open("a", encoding="utf-8") as registro:
                registro.write(f"{a_local(momento):%Y-%m-%d %H:%M:%S} {linea}\n")
        except OSError as error:
            _log.warning("No se pudo anotar el respaldo: %s", error)

    def _limpiar_abandonados(self) -> None:
        """Copias a medias de un apagon; una en curso es siempre mas reciente que el tiempo maximo."""
        limite = time.time() - 2 * MINUTOS_MAXIMOS_RESPALDO * 60
        for parcial in self.ruta.glob(f"diagnostia_*{_PARCIAL}"):
            if parcial.stat().st_mtime < limite:
                parcial.unlink(missing_ok=True)

    def _rotar(self) -> None:
        for _, antiguo in self._guardados()[:-RESPALDOS_CONSERVADOS]:
            antiguo.unlink(missing_ok=True)
