"""Intentos de acceso al portal publico (HIS_INTENTOS_ACCESO)."""

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import IntentoAcceso


class IntentosRepositorio:
    def __init__(self, sesion: AsyncSession) -> None:
        self.s = sesion

    async def registrar(self, codigo: str, ip: str, exitoso: bool) -> None:
        self.s.add(IntentoAcceso(hia_codigo_ingresado=codigo[:20], hia_direccion_ip=ip, hia_exitoso=exitoso))
        await self.s.flush()

    async def fallos_desde(
        self, desde: datetime, ip: str | None = None, codigo: str | None = None
    ) -> list[datetime]:
        """Fechas de los fallos recientes por IP o por codigo, del mas antiguo al mas reciente."""
        consulta = select(IntentoAcceso.hia_fecha_intento).where(
            IntentoAcceso.hia_fecha_intento >= desde, IntentoAcceso.hia_exitoso.is_(False)
        )
        if ip is not None:
            consulta = consulta.where(IntentoAcceso.hia_direccion_ip == func.inet(ip))
        if codigo is not None:
            consulta = consulta.where(IntentoAcceso.hia_codigo_ingresado == codigo)
        return list((await self.s.execute(consulta.order_by(IntentoAcceso.hia_fecha_intento))).scalars())

    async def ultimo_exito(self, desde: datetime, ip: str) -> datetime | None:
        consulta = select(func.max(IntentoAcceso.hia_fecha_intento)).where(
            IntentoAcceso.hia_fecha_intento >= desde,
            IntentoAcceso.hia_exitoso.is_(True),
            IntentoAcceso.hia_direccion_ip == func.inet(ip),
        )
        return (await self.s.execute(consulta)).scalar()
