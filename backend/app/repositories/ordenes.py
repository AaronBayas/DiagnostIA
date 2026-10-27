"""Ordenes de trabajo y sus lineas."""

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import EstadoOrdenTrabajo, EstadoRegistro
from app.models import LineaOrdenTrabajo, OrdenTrabajo


class OrdenesRepositorio:
    def __init__(self, sesion: AsyncSession) -> None:
        self.s = sesion

    async def del_ticket(self, tkt_id: int) -> list[OrdenTrabajo]:
        consulta = (
            select(OrdenTrabajo)
            .where(OrdenTrabajo.tkt_id == tkt_id, OrdenTrabajo.ort_estado != EstadoRegistro.ELIMINADO)
            .order_by(OrdenTrabajo.ort_version)
        )
        return list((await self.s.execute(consulta)).scalars())

    async def por_id(self, ort_id: int, bloquear: bool = False) -> OrdenTrabajo | None:
        consulta = select(OrdenTrabajo).where(
            OrdenTrabajo.ort_id == ort_id, OrdenTrabajo.ort_estado != EstadoRegistro.ELIMINADO
        )
        if bloquear:
            consulta = consulta.with_for_update()
        return (await self.s.execute(consulta)).scalar()

    async def por_version(self, tkt_id: int, version: int) -> OrdenTrabajo | None:
        consulta = select(OrdenTrabajo).where(
            OrdenTrabajo.tkt_id == tkt_id,
            OrdenTrabajo.ort_version == version,
            OrdenTrabajo.ort_estado != EstadoRegistro.ELIMINADO,
        )
        return (await self.s.execute(consulta)).scalar()

    async def siguiente_version(self, tkt_id: int) -> int:
        consulta = select(func.coalesce(func.max(OrdenTrabajo.ort_version), 0)).where(
            OrdenTrabajo.tkt_id == tkt_id
        )
        return int((await self.s.execute(consulta)).scalar_one()) + 1

    async def ultima_enviada(self, tkt_id: int) -> OrdenTrabajo | None:
        """La ultima version que salio de borrador (la que decide RN-13)."""
        consulta = (
            select(OrdenTrabajo)
            .where(
                OrdenTrabajo.tkt_id == tkt_id,
                OrdenTrabajo.ort_estado != EstadoRegistro.ELIMINADO,
                OrdenTrabajo.ort_estado_orden != EstadoOrdenTrabajo.BORRADOR,
            )
            .order_by(OrdenTrabajo.ort_version.desc())
            .limit(1)
        )
        return (await self.s.execute(consulta)).scalar()

    async def agregar(self, orden: OrdenTrabajo) -> OrdenTrabajo:
        self.s.add(orden)
        await self.s.flush()
        await self.s.refresh(orden)
        return orden

    async def reemplazar_lineas(self, ort_id: int, lineas: list[LineaOrdenTrabajo]) -> None:
        await self.s.execute(delete(LineaOrdenTrabajo).where(LineaOrdenTrabajo.ort_id == ort_id))
        for linea in lineas:
            linea.ort_id = ort_id
        self.s.add_all(lineas)
        await self.s.flush()

    async def recargar(self, orden: OrdenTrabajo) -> OrdenTrabajo:
        await self.s.refresh(orden)
        await self.s.refresh(orden, ["lineas"])
        return orden
