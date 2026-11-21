"""Consultas de supervision sobre las vistas SQL (VW_KPI_TICKETS, VW_TIEMPO_PROMEDIO_ESTADO...)."""

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import EstadoRegistro, EstadoReparacion
from app.domain.estado_ticket import ESTADOS_FINALES
from app.domain.rendimiento import FilaTicket
from app.models import FechaEstimada, HistorialEstado, Ticket


class SupervisionRepositorio:
    def __init__(self, sesion: AsyncSession) -> None:
        self.s = sesion

    async def kpis(self) -> dict[str, int]:
        fila = (
            await self.s.execute(text("SELECT activos, finalizados_mes, cancelados_mes FROM vw_kpi_tickets"))
        ).one()
        return {
            "activos": fila.activos,
            "finalizados_mes": fila.finalizados_mes,
            "cancelados_mes": fila.cancelados_mes,
        }

    async def tiempo_promedio_por_estado(self) -> dict[str, float]:
        filas = await self.s.execute(
            text(
                "SELECT estado::text AS estado, EXTRACT(EPOCH FROM promedio) AS segundos FROM vw_tiempo_promedio_estado"
            )
        )
        return {f.estado: float(f.segundos) for f in filas}

    async def activos_al(self, momento: datetime) -> int:
        """Tickets que estaban activos en un momento dado (para la variacion semanal)."""
        cerrados = (
            select(HistorialEstado.tkt_id)
            .where(
                HistorialEstado.het_estado_reparacion.in_(ESTADOS_FINALES),
                HistorialEstado.het_fecha_cambio <= momento,
            )
            .scalar_subquery()
        )
        consulta = select(func.count()).where(
            Ticket.tkt_estado == EstadoRegistro.ACTIVO,
            Ticket.tkt_fecha_creacion <= momento,
            Ticket.tkt_id.not_in(cerrados),
        )
        return int((await self.s.execute(consulta)).scalar_one())

    async def cerrados_entre(self, estado: str, desde: datetime, hasta: datetime) -> int:
        consulta = select(func.count()).where(
            HistorialEstado.het_estado_reparacion == estado,
            HistorialEstado.het_fecha_cambio >= desde,
            HistorialEstado.het_fecha_cambio < hasta,
        )
        return int((await self.s.execute(consulta)).scalar_one())

    async def filas_rendimiento(self, tecnicos: list[int], desde: datetime) -> list[FilaTicket]:
        """Tickets de esos tecnicos abiertos o con creacion, Listo o Cancelado desde `desde`."""
        if not tecnicos:
            return []

        def primera(estado: EstadoReparacion) -> Any:
            return (
                select(func.min(HistorialEstado.het_fecha_cambio))
                .where(
                    HistorialEstado.tkt_id == Ticket.tkt_id,
                    HistorialEstado.het_estado_reparacion == estado,
                )
                .scalar_subquery()
            )

        estimada = (
            select(func.max(FechaEstimada.fes_fecha_estimada))
            .where(
                FechaEstimada.tkt_id == Ticket.tkt_id,
                FechaEstimada.fes_estado_reparacion == EstadoReparacion.LISTO,
                FechaEstimada.fes_estado == EstadoRegistro.ACTIVO,
            )
            .scalar_subquery()
        )
        listo, cancelado = primera(EstadoReparacion.LISTO), primera(EstadoReparacion.CANCELADO)
        consulta = select(Ticket.usr_id_tecnico, Ticket.tkt_fecha_creacion, listo, cancelado, estimada).where(
            Ticket.tkt_estado == EstadoRegistro.ACTIVO,
            Ticket.usr_id_tecnico.in_(tecnicos),
            or_(
                Ticket.tkt_estado_reparacion.not_in(ESTADOS_FINALES),
                Ticket.tkt_fecha_creacion >= desde,
                listo >= desde,
                cancelado >= desde,
            ),
        )
        return [FilaTicket(*fila) for fila in (await self.s.execute(consulta)).all()]

    async def creados_desde(self, desde: datetime) -> int:
        consulta = select(func.count()).where(
            Ticket.tkt_estado == EstadoRegistro.ACTIVO, Ticket.tkt_fecha_creacion >= desde
        )
        return int((await self.s.execute(consulta)).scalar_one())

    async def linea_tiempo_cliente(self, tkt_id: int) -> list[dict[str, Any]]:
        filas = await self.s.execute(
            text(
                "SELECT etapa::text AS etapa, orden, fecha_real, fecha_estimada FROM vw_linea_tiempo_cliente "
                "WHERE tkt_id = :tkt ORDER BY orden"
            ),
            {"tkt": tkt_id},
        )
        return [dict(f._mapping) for f in filas]


__all__ = ["SupervisionRepositorio", "timedelta"]
