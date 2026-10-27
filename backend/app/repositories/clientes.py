"""Clientes y dispositivos."""

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import EstadoRegistro
from app.models import Cliente, Dispositivo


class ClientesRepositorio:
    def __init__(self, sesion: AsyncSession) -> None:
        self.s = sesion

    def _activos(self) -> Select[Cliente]:
        return select(Cliente).where(Cliente.cli_estado != EstadoRegistro.ELIMINADO)

    async def por_id(self, cli_id: int) -> Cliente | None:
        return await self.s.get(Cliente, cli_id)

    async def por_identificacion(self, identificacion: str) -> Cliente | None:
        return (
            await self.s.execute(self._activos().where(Cliente.cli_identificacion == identificacion))
        ).scalar()

    async def por_telefono(self, telefono: str) -> Cliente | None:
        consulta = self._activos().where(Cliente.cli_telefono == telefono).order_by(Cliente.cli_id.desc())
        return (await self.s.execute(consulta.limit(1))).scalar()

    async def por_telefono_y_correo(self, telefono: str, correo: str) -> Cliente | None:
        consulta = self._activos().where(
            Cliente.cli_telefono == telefono, func.lower(Cliente.cli_correo) == correo.lower()
        )
        return (await self.s.execute(consulta.limit(1))).scalar()

    async def agregar(self, cliente: Cliente) -> Cliente:
        self.s.add(cliente)
        await self.s.flush()
        return cliente


class DispositivosRepositorio:
    def __init__(self, sesion: AsyncSession) -> None:
        self.s = sesion

    async def por_serial(self, serial: str, bloquear: bool = False) -> Dispositivo | None:
        consulta = select(Dispositivo).where(
            func.upper(Dispositivo.dis_numero_serie) == serial.strip().upper()
        )
        if bloquear:
            consulta = consulta.with_for_update(of=Dispositivo)
        return (await self.s.execute(consulta)).unique().scalar()

    async def agregar(self, dispositivo: Dispositivo) -> Dispositivo:
        self.s.add(dispositivo)
        await self.s.flush()
        await self.s.refresh(dispositivo)
        return dispositivo
