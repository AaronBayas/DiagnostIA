"""Acceso a datos del personal y sus especialidades."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import EstadoRegistro, RolUsuario
from app.domain.estado_ticket import ESTADOS_FINALES
from app.models import Ticket, TipoDispositivo, Usuario, UsuarioEspecialidad


class UsuariosRepositorio:
    def __init__(self, sesion: AsyncSession) -> None:
        self.s = sesion

    async def por_id(self, usr_id: int) -> Usuario | None:
        return await self.s.get(Usuario, usr_id)

    async def por_id_bloqueado(self, usr_id: int) -> Usuario | None:
        return (
            await self.s.execute(select(Usuario).where(Usuario.usr_id == usr_id).with_for_update())
        ).scalar()

    async def por_nombre_usuario(self, nombre: str) -> Usuario | None:
        consulta = select(Usuario).where(func.lower(Usuario.usr_nombre_usuario) == nombre.lower())
        return (await self.s.execute(consulta)).scalar()

    async def por_correo(self, correo: str) -> Usuario | None:
        consulta = select(Usuario).where(func.lower(Usuario.usr_correo) == correo.lower())
        return (await self.s.execute(consulta)).scalar()

    async def nombres_con_prefijo(self, prefijo: str) -> list[str]:
        consulta = select(Usuario.usr_nombre_usuario).where(Usuario.usr_nombre_usuario.like(f"{prefijo}%"))
        return list((await self.s.execute(consulta)).scalars())

    async def correo_en_uso(self, correo: str, excluir_id: int | None = None) -> bool:
        consulta = select(Usuario.usr_id).where(func.lower(Usuario.usr_correo) == correo.lower())
        if excluir_id is not None:
            consulta = consulta.where(Usuario.usr_id != excluir_id)
        return (await self.s.execute(consulta)).first() is not None

    async def agregar(self, usuario: Usuario) -> Usuario:
        self.s.add(usuario)
        await self.s.flush()
        return usuario

    async def especialidades(self, usr_id: int) -> list[TipoDispositivo]:
        consulta = (
            select(TipoDispositivo)
            .join(UsuarioEspecialidad, UsuarioEspecialidad.tdi_id == TipoDispositivo.tdi_id)
            .where(
                UsuarioEspecialidad.usr_id == usr_id, UsuarioEspecialidad.ues_estado == EstadoRegistro.ACTIVO
            )
            .order_by(TipoDispositivo.tdi_nombre)
        )
        return list((await self.s.execute(consulta)).scalars())

    async def especialidades_por_usuario(self, ids: list[int]) -> dict[int, list[str]]:
        consulta = (
            select(UsuarioEspecialidad.usr_id, TipoDispositivo.tdi_nombre)
            .join(TipoDispositivo, TipoDispositivo.tdi_id == UsuarioEspecialidad.tdi_id)
            .where(
                UsuarioEspecialidad.usr_id.in_(ids), UsuarioEspecialidad.ues_estado == EstadoRegistro.ACTIVO
            )
            .order_by(TipoDispositivo.tdi_nombre)
        )
        resultado: dict[int, list[str]] = {i: [] for i in ids}
        for usr_id, nombre in await self.s.execute(consulta):
            resultado[usr_id].append(nombre)
        return resultado

    async def reemplazar_especialidades(self, usr_id: int, tdi_ids: set[int]) -> None:
        actuales = {
            fila.tdi_id: fila
            for fila in (
                await self.s.execute(select(UsuarioEspecialidad).where(UsuarioEspecialidad.usr_id == usr_id))
            ).scalars()
        }
        for tdi_id, fila in actuales.items():
            fila.ues_estado = EstadoRegistro.ACTIVO if tdi_id in tdi_ids else EstadoRegistro.INACTIVO
        for tdi_id in tdi_ids - actuales.keys():
            self.s.add(UsuarioEspecialidad(usr_id=usr_id, tdi_id=tdi_id))
        await self.s.flush()

    async def tecnicos(self) -> list[Usuario]:
        consulta = (
            select(Usuario)
            .where(Usuario.usr_rol == RolUsuario.TECNICO, Usuario.usr_estado != EstadoRegistro.ELIMINADO)
            .order_by(Usuario.usr_nombres, Usuario.usr_primer_apellido)
        )
        return list((await self.s.execute(consulta)).scalars())

    async def tickets_activos_por_tecnico(self, ids: list[int] | None = None) -> dict[int, int]:
        consulta = (
            select(Ticket.usr_id_tecnico, func.count())
            .where(
                Ticket.tkt_estado == EstadoRegistro.ACTIVO,
                Ticket.tkt_estado_reparacion.not_in(ESTADOS_FINALES),
            )
            .group_by(Ticket.usr_id_tecnico)
        )
        if ids is not None:
            consulta = consulta.where(Ticket.usr_id_tecnico.in_(ids))
        return {usr_id: total for usr_id, total in await self.s.execute(consulta)}

    async def tecnicos_con_especialidad(self, tdi_id: int) -> list[Usuario]:
        consulta = (
            select(Usuario)
            .join(UsuarioEspecialidad, UsuarioEspecialidad.usr_id == Usuario.usr_id)
            .where(
                Usuario.usr_rol == RolUsuario.TECNICO,
                Usuario.usr_estado == EstadoRegistro.ACTIVO,
                UsuarioEspecialidad.tdi_id == tdi_id,
                UsuarioEspecialidad.ues_estado == EstadoRegistro.ACTIVO,
            )
            .order_by(Usuario.usr_nombres)
        )
        return list((await self.s.execute(consulta)).scalars())

    async def tiene_especialidad(self, usr_id: int, tdi_id: int) -> bool:
        consulta = select(UsuarioEspecialidad).where(
            UsuarioEspecialidad.usr_id == usr_id,
            UsuarioEspecialidad.tdi_id == tdi_id,
            UsuarioEspecialidad.ues_estado == EstadoRegistro.ACTIVO,
        )
        return (await self.s.execute(consulta)).first() is not None

    async def administradores_activos(self) -> list[Usuario]:
        consulta = select(Usuario).where(
            Usuario.usr_rol == RolUsuario.ADMINISTRADOR, Usuario.usr_estado == EstadoRegistro.ACTIVO
        )
        return list((await self.s.execute(consulta)).scalars())
