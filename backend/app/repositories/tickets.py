"""Tickets, historial de estados, fechas estimadas e imagenes."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import EstadoRegistro, EstadoReparacion
from app.domain.estado_ticket import ESTADOS_FINALES
from app.models import (
    Cliente,
    Dispositivo,
    FechaEstimada,
    HistorialEstado,
    ImagenTicket,
    Marca,
    Ticket,
    TipoDispositivo,
)


@dataclass(frozen=True)
class FiltroTickets:
    texto: str | None = None
    estado: EstadoReparacion | None = None
    tecnico_id: int | None = None
    desde: datetime | None = None
    hasta: datetime | None = None
    solo_activos: bool = False
    mas_antiguos: bool = False


class TicketsRepositorio:
    def __init__(self, sesion: AsyncSession) -> None:
        self.s = sesion

    def _base(self) -> Select[Ticket]:
        return select(Ticket).where(Ticket.tkt_estado != EstadoRegistro.ELIMINADO)

    async def por_codigo(self, codigo: str) -> Ticket | None:
        consulta = self._base().where(Ticket.tkt_codigo_seguimiento == codigo.strip().upper())
        return (await self.s.execute(consulta)).unique().scalar()

    async def por_id(self, tkt_id: int) -> Ticket | None:
        return (await self.s.execute(self._base().where(Ticket.tkt_id == tkt_id))).unique().scalar()

    async def codigo_existe(self, codigo: str) -> bool:
        consulta = select(Ticket.tkt_id).where(Ticket.tkt_codigo_seguimiento == codigo)
        return (await self.s.execute(consulta)).first() is not None

    async def agregar(self, ticket: Ticket) -> Ticket:
        self.s.add(ticket)
        await self.s.flush()
        return ticket

    def _filtrar(self, filtro: FiltroTickets) -> Select[Ticket]:
        consulta = (
            self._base()
            .join(Cliente, Cliente.cli_id == Ticket.cli_id)
            .join(Dispositivo, Dispositivo.dis_id == Ticket.dis_id)
            .join(Marca, Marca.mar_id == Dispositivo.mar_id)
            .join(TipoDispositivo, TipoDispositivo.tdi_id == Dispositivo.tdi_id)
        )
        if filtro.texto:
            patron = f"%{filtro.texto.strip()}%"
            consulta = consulta.where(
                or_(
                    Ticket.tkt_codigo_seguimiento.ilike(patron),
                    Cliente.cli_nombre_completo.ilike(patron),
                    Dispositivo.dis_numero_serie.ilike(patron),
                    Dispositivo.dis_modelo.ilike(patron),
                    Marca.mar_nombre.ilike(patron),
                    TipoDispositivo.tdi_nombre.ilike(patron),
                )
            )
        if filtro.estado:
            consulta = consulta.where(Ticket.tkt_estado_reparacion == filtro.estado)
        if filtro.tecnico_id:
            consulta = consulta.where(Ticket.usr_id_tecnico == filtro.tecnico_id)
        if filtro.desde:
            consulta = consulta.where(Ticket.tkt_fecha_creacion >= filtro.desde)
        if filtro.hasta:
            consulta = consulta.where(Ticket.tkt_fecha_creacion < filtro.hasta)
        if filtro.solo_activos:
            consulta = consulta.where(Ticket.tkt_estado_reparacion.not_in(ESTADOS_FINALES))
        return consulta

    async def listar(self, filtro: FiltroTickets, limite: int, desplazamiento: int = 0) -> list[Ticket]:
        orden = Ticket.tkt_fecha_creacion.asc() if filtro.mas_antiguos else Ticket.tkt_fecha_creacion.desc()
        consulta = self._filtrar(filtro).order_by(orden).limit(limite).offset(desplazamiento)
        return list((await self.s.execute(consulta)).unique().scalars())

    async def contar(self, filtro: FiltroTickets) -> int:
        subconsulta = self._filtrar(filtro).with_only_columns(Ticket.tkt_id).subquery()
        return int((await self.s.execute(select(func.count()).select_from(subconsulta))).scalar_one())

    async def contar_por_estado(self, tecnico_id: int | None = None) -> dict[EstadoReparacion, int]:
        consulta = (
            select(Ticket.tkt_estado_reparacion, func.count())
            .where(Ticket.tkt_estado == EstadoRegistro.ACTIVO)
            .group_by(Ticket.tkt_estado_reparacion)
        )
        if tecnico_id is not None:
            consulta = consulta.where(Ticket.usr_id_tecnico == tecnico_id)
        conteo = {estado: 0 for estado in EstadoReparacion}
        for estado, total in await self.s.execute(consulta):
            conteo[estado] = total
        return conteo

    async def del_cliente(self, cli_id: int) -> list[Ticket]:
        consulta = self._base().where(Ticket.cli_id == cli_id).order_by(Ticket.tkt_fecha_creacion.desc())
        return list((await self.s.execute(consulta)).unique().scalars())

    async def del_dispositivo(self, dis_id: int) -> list[Ticket]:
        consulta = self._base().where(Ticket.dis_id == dis_id).order_by(Ticket.tkt_fecha_creacion.desc())
        return list((await self.s.execute(consulta)).unique().scalars())


class HistorialRepositorio:
    def __init__(self, sesion: AsyncSession) -> None:
        self.s = sesion

    async def registrar(
        self, tkt_id: int, estado: EstadoReparacion, usr_id: int | None, notas: str | None = None
    ) -> HistorialEstado:
        """Inserta el cambio; el trigger valida la transicion y sincroniza el ticket."""
        fila = HistorialEstado(tkt_id=tkt_id, het_estado_reparacion=estado, usr_id=usr_id, het_notas=notas)
        self.s.add(fila)
        await self.s.flush()
        ticket = await self.s.get(Ticket, tkt_id)
        if ticket is not None:
            await self.s.refresh(ticket, ["tkt_estado_reparacion", "tkt_fecha_actualizacion"])
        return fila

    async def del_ticket(self, tkt_id: int) -> list[HistorialEstado]:
        consulta = (
            select(HistorialEstado)
            .where(HistorialEstado.tkt_id == tkt_id)
            .order_by(HistorialEstado.het_fecha_cambio)
        )
        return list((await self.s.execute(consulta)).scalars())


class FechasEstimadasRepositorio:
    def __init__(self, sesion: AsyncSession) -> None:
        self.s = sesion

    async def del_ticket(self, tkt_id: int) -> list[FechaEstimada]:
        consulta = select(FechaEstimada).where(
            FechaEstimada.tkt_id == tkt_id, FechaEstimada.fes_estado == EstadoRegistro.ACTIVO
        )
        return list((await self.s.execute(consulta)).scalars())

    async def guardar(
        self, tkt_id: int, fechas: dict[EstadoReparacion, datetime], usr_id: int | None
    ) -> None:
        actuales = {f.fes_estado_reparacion: f for f in await self.del_ticket(tkt_id)}
        for estado, fecha in fechas.items():
            if estado in actuales:
                actuales[estado].fes_fecha_estimada = fecha
                actuales[estado].usr_id = usr_id
            else:
                self.s.add(
                    FechaEstimada(
                        tkt_id=tkt_id, fes_estado_reparacion=estado, fes_fecha_estimada=fecha, usr_id=usr_id
                    )
                )
        await self.s.flush()


class ImagenesRepositorio:
    def __init__(self, sesion: AsyncSession) -> None:
        self.s = sesion

    async def del_ticket(self, tkt_id: int) -> list[ImagenTicket]:
        consulta = (
            select(ImagenTicket)
            .where(ImagenTicket.tkt_id == tkt_id, ImagenTicket.img_estado == EstadoRegistro.ACTIVO)
            .order_by(ImagenTicket.img_posicion)
        )
        return list((await self.s.execute(consulta)).scalars())

    async def agregar(self, imagen: ImagenTicket) -> None:
        self.s.add(imagen)
        await self.s.flush()
