"""Confirmaciones de ingreso."""

from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import EstadoConfirmacion, EstadoRegistro
from app.models import ConfirmacionIngreso


class ConfirmacionesRepositorio:
    def __init__(self, sesion: AsyncSession) -> None:
        self.s = sesion

    async def por_id(self, cin_id: int, bloquear: bool = False) -> ConfirmacionIngreso | None:
        consulta = select(ConfirmacionIngreso).where(
            ConfirmacionIngreso.cin_id == cin_id, ConfirmacionIngreso.cin_estado == EstadoRegistro.ACTIVO
        )
        if bloquear:
            consulta = consulta.with_for_update()
        return (await self.s.execute(consulta)).scalar()

    async def por_hash(self, hash_token: str, bloquear: bool = False) -> ConfirmacionIngreso | None:
        consulta = select(ConfirmacionIngreso).where(ConfirmacionIngreso.cin_hash_token == hash_token)
        if bloquear:
            consulta = consulta.with_for_update()
        return (await self.s.execute(consulta)).scalar()

    async def por_ticket(self, tkt_id: int) -> ConfirmacionIngreso | None:
        consulta = select(ConfirmacionIngreso).where(ConfirmacionIngreso.tkt_id == tkt_id)
        return (await self.s.execute(consulta)).scalar()

    async def agregar(self, confirmacion: ConfirmacionIngreso) -> ConfirmacionIngreso:
        self.s.add(confirmacion)
        await self.s.flush()
        return confirmacion

    async def sin_ticket_del_usuario(self, usr_id: int) -> list[ConfirmacionIngreso]:
        """Confirmaciones pendientes o aceptadas que aun no se guardaron como ticket."""
        consulta = (
            select(ConfirmacionIngreso)
            .where(
                ConfirmacionIngreso.usr_id == usr_id,
                ConfirmacionIngreso.tkt_id.is_(None),
                ConfirmacionIngreso.cin_estado == EstadoRegistro.ACTIVO,
                ConfirmacionIngreso.cin_estado_confirmacion.in_(
                    [EstadoConfirmacion.PENDIENTE, EstadoConfirmacion.ACEPTADA]
                ),
            )
            .order_by(ConfirmacionIngreso.cin_fecha_envio.desc())
        )
        return list((await self.s.execute(consulta)).scalars())

    async def expirar_vencidas(self, momento: datetime) -> int:
        resultado = await self.s.execute(
            update(ConfirmacionIngreso)
            .where(
                ConfirmacionIngreso.cin_estado_confirmacion == EstadoConfirmacion.PENDIENTE,
                ConfirmacionIngreso.cin_fecha_expiracion <= momento,
            )
            .values(cin_estado_confirmacion=EstadoConfirmacion.EXPIRADA)
        )
        return int(resultado.rowcount or 0)  # type: ignore[attr-defined]
