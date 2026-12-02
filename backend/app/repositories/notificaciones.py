"""Avisos al cliente (outbox) y avisos internos."""

from datetime import datetime

from sqlalchemy import func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import MINUTOS_REINTENTO_AVISOS
from app.db.sesion import CLAVE_AVISOS_NUEVOS
from app.domain.enums import EstadoEnvio, EstadoRegistro, TipoNotificacionCliente
from app.models import NotificacionCliente, NotificacionUsuario


class NotificacionesClienteRepositorio:
    def __init__(self, sesion: AsyncSession) -> None:
        self.s = sesion

    async def agregar(self, aviso: NotificacionCliente) -> NotificacionCliente:
        self.s.add(aviso)
        await self.s.flush()
        self.s.info[CLAVE_AVISOS_NUEVOS] = True
        return aviso

    async def por_id(self, ncl_id: int, bloquear: bool = False) -> NotificacionCliente | None:
        consulta = select(NotificacionCliente).where(NotificacionCliente.ncl_id == ncl_id)
        if bloquear:
            consulta = consulta.with_for_update(skip_locked=True)
        return (await self.s.execute(consulta)).scalar()

    async def del_ticket(self, tkt_id: int) -> list[NotificacionCliente]:
        consulta = (
            select(NotificacionCliente)
            .where(
                NotificacionCliente.tkt_id == tkt_id, NotificacionCliente.ncl_estado == EstadoRegistro.ACTIVO
            )
            .order_by(NotificacionCliente.ncl_fecha_creacion.desc(), NotificacionCliente.ncl_id.desc())
        )
        return list((await self.s.execute(consulta)).scalars())

    async def de_confirmacion(self, cin_id: int) -> NotificacionCliente | None:
        consulta = (
            select(NotificacionCliente)
            .where(NotificacionCliente.cin_id == cin_id)
            .order_by(NotificacionCliente.ncl_id.desc())
            .limit(1)
        )
        return (await self.s.execute(consulta)).scalar()

    async def listos_para_enviar(self, momento: datetime, limite: int = 20) -> list[NotificacionCliente]:
        """Pendientes y fallidos cuyo reintento ya toca (1, 5 y 15 min); bloquea las filas tomadas."""
        condiciones = [NotificacionCliente.ncl_estado_envio == EstadoEnvio.PENDIENTE]
        for intento, minutos in enumerate(MINUTOS_REINTENTO_AVISOS, start=1):
            condiciones.append(
                (NotificacionCliente.ncl_estado_envio == EstadoEnvio.FALLIDO)
                & (NotificacionCliente.ncl_intentos == intento)
                & (
                    NotificacionCliente.ncl_fecha_actualizacion
                    <= momento - func.make_interval(0, 0, 0, 0, 0, minutos)
                )
            )
        consulta = (
            select(NotificacionCliente)
            .where(
                or_(*condiciones),
                NotificacionCliente.ncl_estado == EstadoRegistro.ACTIVO,
                NotificacionCliente.ncl_tipo != TipoNotificacionCliente.CONFIRMACION_INGRESO,
            )
            .order_by(NotificacionCliente.ncl_fecha_creacion)
            .limit(limite)
            .with_for_update(skip_locked=True)
        )
        return list((await self.s.execute(consulta)).scalars())


class NotificacionesUsuarioRepositorio:
    def __init__(self, sesion: AsyncSession) -> None:
        self.s = sesion

    async def agregar_varias(self, avisos: list[NotificacionUsuario]) -> None:
        self.s.add_all(avisos)
        await self.s.flush()

    async def del_usuario(self, usr_id: int, limite: int, desplazamiento: int) -> list[NotificacionUsuario]:
        consulta = (
            select(NotificacionUsuario)
            .where(
                NotificacionUsuario.usr_id == usr_id, NotificacionUsuario.nus_estado == EstadoRegistro.ACTIVO
            )
            .order_by(NotificacionUsuario.nus_fecha_creacion.desc(), NotificacionUsuario.nus_id.desc())
            .limit(limite)
            .offset(desplazamiento)
        )
        return list((await self.s.execute(consulta)).scalars())

    async def sin_leer(self, usr_id: int) -> int:
        consulta = select(func.count()).where(
            NotificacionUsuario.usr_id == usr_id,
            NotificacionUsuario.nus_fecha_lectura.is_(None),
            NotificacionUsuario.nus_estado == EstadoRegistro.ACTIVO,
        )
        return int((await self.s.execute(consulta)).scalar_one())

    async def marcar_leidas(self, usr_id: int, momento: datetime, nus_id: int | None = None) -> int:
        sentencia = update(NotificacionUsuario).where(
            NotificacionUsuario.usr_id == usr_id, NotificacionUsuario.nus_fecha_lectura.is_(None)
        )
        if nus_id is not None:
            sentencia = sentencia.where(NotificacionUsuario.nus_id == nus_id)
        resultado = await self.s.execute(sentencia.values(nus_fecha_lectura=momento))
        return int(resultado.rowcount or 0)  # type: ignore[attr-defined]
