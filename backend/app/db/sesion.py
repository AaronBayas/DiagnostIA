"""Motor asincrono y sesion por peticion (Unit of Work)."""

from collections.abc import AsyncIterator

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import obtener_configuracion
from app.core.errores import ErrorDominio
from app.workers.senal import despertar

_motor: AsyncEngine | None = None
_fabrica: async_sessionmaker[AsyncSession] | None = None


def obtener_motor() -> AsyncEngine:
    global _motor, _fabrica
    if _motor is None:
        _motor = create_async_engine(
            obtener_configuracion().database_url, pool_size=10, max_overflow=5, pool_pre_ping=True
        )
        _fabrica = async_sessionmaker(_motor, expire_on_commit=False)
    return _motor


def fabrica_sesiones() -> async_sessionmaker[AsyncSession]:
    obtener_motor()
    assert _fabrica is not None
    return _fabrica


async def cerrar_motor() -> None:
    global _motor, _fabrica
    if _motor is not None:
        await _motor.dispose()
    _motor, _fabrica = None, None


CLAVE_AVISOS_NUEVOS = "avisos_nuevos"


async def _confirmar(sesion: AsyncSession) -> None:
    await sesion.commit()
    # Los avisos recien confirmados salen ya, sin esperar el siguiente ciclo del trabajador
    if sesion.info.pop(CLAVE_AVISOS_NUEVOS, False):
        despertar()


async def obtener_sesion() -> AsyncIterator[AsyncSession]:
    """Una transaccion por peticion: confirma al terminar o revierte ante cualquier error."""
    async with fabrica_sesiones()() as sesion:
        try:
            yield sesion
            await _confirmar(sesion)
        except ErrorDominio as error:
            await (_confirmar(sesion) if error.confirmar_transaccion else sesion.rollback())
            raise
        except BaseException:
            await sesion.rollback()
            raise


async def comprobar_bd() -> bool:
    try:
        async with obtener_motor().connect() as conexion:
            await conexion.execute(text("SELECT 1"))
        return True
    except Exception:
        return False
