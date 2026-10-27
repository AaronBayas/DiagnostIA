"""Consultas de supervision sobre las vistas SQL (VW_KPI_TICKETS, VW_TIEMPO_PROMEDIO_ESTADO...)."""

from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import EstadoRegistro
from app.domain.estado_ticket import ESTADOS_FINALES
from app.models import HistorialEstado, Ticket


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
