"""Gestion de tecnicos y reasignacion de tickets (CU-02, CU-03; RN-01 a RN-06)."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.messaging.plantillas import mensaje_bienvenida_tecnico
from app.adapters.messaging.puerto import CanalMensajes, ErrorEnvio
from app.adapters.storage.almacenamiento import Almacenamiento, preparar_imagen
from app.core.errores import NoEncontradoError, ReglaNegocioError
from app.core.registro import obtener_logger
from app.core.seguridad import generar_contrasena_provisional, hashear_contrasena
from app.domain.enums import EstadoRegistro, RolUsuario, TipoNotificacionUsuario
from app.domain.estado_ticket import ESTADOS_FINALES
from app.domain.valores import usuario_base, usuario_disponible
from app.models import Ticket, Usuario
from app.repositories.catalogos import CatalogosRepositorio
from app.repositories.tickets import FiltroTickets, TicketsRepositorio
from app.repositories.usuarios import UsuariosRepositorio
from app.schemas.auth import (
    TecnicoCreadoSalida,
    TecnicoDisponibleSalida,
    TecnicoEntrada,
    TecnicoSalida,
)
from app.schemas.tickets import TicketFila
from app.services.avisos import AvisosServicio, contexto_base
from app.services.contexto import Actor
from app.services.mapeo import ticket_fila, tipo_salida, url_foto_usuario

LIMITE_TICKETS_TECNICO = 200
_log = obtener_logger("tecnicos")


class TecnicosServicio:
    def __init__(
        self, sesion: AsyncSession, avisos: AvisosServicio, correo: CanalMensajes | None = None
    ) -> None:
        """`correo` envia la bienvenida al tecnico nuevo; sin canal (datos de demostracion) no se envia."""
        self.s = sesion
        self.correo = correo
        self.usuarios = UsuariosRepositorio(sesion)
        self.catalogos = CatalogosRepositorio(sesion)
        self.tickets = TicketsRepositorio(sesion)
        self.avisos = avisos

    async def _salida(self, tecnico: Usuario, activos: int | None = None) -> TecnicoSalida:
        especialidades = await self.usuarios.especialidades(tecnico.usr_id)
        if activos is None:
            activos = (await self.usuarios.tickets_activos_por_tecnico([tecnico.usr_id])).get(
                tecnico.usr_id, 0
            )
        return TecnicoSalida(
            id=tecnico.usr_id,
            usuario=tecnico.usr_nombre_usuario,
            nombres=tecnico.usr_nombres,
            primer_apellido=tecnico.usr_primer_apellido,
            segundo_apellido=tecnico.usr_segundo_apellido,
            nombre_completo=tecnico.nombre_completo,
            correo=tecnico.usr_correo,
            foto_url=url_foto_usuario(tecnico),
            especialidades=[tipo_salida(t) for t in especialidades],
            tickets_activos=activos,
            estado=tecnico.usr_estado,
        )

    async def listar(self) -> list[TecnicoSalida]:
        tecnicos = await self.usuarios.tecnicos()
        activos = await self.usuarios.tickets_activos_por_tecnico()
        return [await self._salida(t, activos.get(t.usr_id, 0)) for t in tecnicos]

    async def sugerir_usuario(self, nombres: str, primer: str, segundo: str | None) -> str:
        base = usuario_base(nombres, primer, segundo)
        if len(base) < 3:
            return base
        return usuario_disponible(base, await self.usuarios.nombres_con_prefijo(base))

    async def _validar_especialidades(self, ids: list[int]) -> set[int]:
        for tdi_id in ids:
            if await self.catalogos.tipo(tdi_id) is None:
                raise ReglaNegocioError(
                    "Una de las especialidades no existe.", "ESPECIALIDAD_INVALIDA", "especialidades"
                )
        return set(ids)

    async def crear(self, entrada: TecnicoEntrada, actor: Actor) -> TecnicoCreadoSalida:
        if await self.usuarios.correo_en_uso(entrada.correo):
            raise ReglaNegocioError("Ese correo ya está registrado.", "CORREO_REPETIDO", "correo")
        especialidades = await self._validar_especialidades(entrada.especialidades)
        nombre_usuario = await self.sugerir_usuario(
            entrada.nombres, entrada.primer_apellido, entrada.segundo_apellido
        )
        if len(nombre_usuario) < 3:
            raise ReglaNegocioError(
                "Los nombres no generan un usuario válido.", "USUARIO_INVALIDO", "nombres"
            )
        provisional = generar_contrasena_provisional()
        tecnico = await self.usuarios.agregar(
            Usuario(
                usr_nombre_usuario=nombre_usuario,
                usr_nombres=entrada.nombres,
                usr_primer_apellido=entrada.primer_apellido,
                usr_segundo_apellido=entrada.segundo_apellido,
                usr_correo=entrada.correo.lower(),
                usr_hash_contrasena=hashear_contrasena(provisional),
                usr_rol=RolUsuario.TECNICO,
                usr_debe_cambiar_contrasena=True,
                usr_id_creador=actor.id,
            )
        )
        await self.usuarios.reemplazar_especialidades(tecnico.usr_id, especialidades)
        return TecnicoCreadoSalida(
            tecnico=await self._salida(tecnico, 0),
            contrasena_provisional=provisional,
            correo_enviado=await self._enviar_bienvenida(tecnico, provisional),
        )

    async def _enviar_bienvenida(self, tecnico: Usuario, provisional: str) -> bool:
        """La contrasena provisional existe en claro solo en esta peticion, asi que el correo sale aqui
        y no por la cola. Si falla, el tecnico se crea igual y el administrador entrega las credenciales."""
        if self.correo is None:
            return False
        cfg = await self.catalogos.configuracion()
        contexto = contexto_base(cfg, self.avisos.cfg_app.app_url_publica, tecnico.usr_nombres)
        contexto.usuario, contexto.contrasena = tecnico.usr_nombre_usuario, provisional
        try:
            await self.correo.enviar(tecnico.usr_correo, mensaje_bienvenida_tecnico(contexto))
        except ErrorEnvio as error:
            _log.warning("No se envió la bienvenida al técnico %s: %s", tecnico.usr_id, error)
            return False
        return True

    async def _tecnico(self, usr_id: int) -> Usuario:
        tecnico = await self.usuarios.por_id(usr_id)
        if (
            tecnico is None
            or tecnico.usr_rol != RolUsuario.TECNICO
            or tecnico.usr_estado == EstadoRegistro.ELIMINADO
        ):
            raise NoEncontradoError("No encontramos ese técnico.")
        return tecnico

    async def editar(self, usr_id: int, entrada: TecnicoEntrada) -> TecnicoSalida:
        tecnico = await self._tecnico(usr_id)
        if await self.usuarios.correo_en_uso(entrada.correo, usr_id):
            raise ReglaNegocioError("Ese correo ya está registrado.", "CORREO_REPETIDO", "correo")
        especialidades = await self._validar_especialidades(entrada.especialidades)
        await self._validar_retiro_especialidades(usr_id, especialidades)
        tecnico.usr_nombres = entrada.nombres
        tecnico.usr_primer_apellido = entrada.primer_apellido
        tecnico.usr_segundo_apellido = entrada.segundo_apellido
        tecnico.usr_correo = entrada.correo.lower()
        await self.usuarios.reemplazar_especialidades(usr_id, especialidades)
        return await self._salida(tecnico)

    async def _validar_retiro_especialidades(self, usr_id: int, nuevas: set[int]) -> None:
        """No se quita una especialidad mientras el tecnico tenga tickets activos de ese tipo."""
        activos = await self.tickets.listar(
            FiltroTickets(tecnico_id=usr_id, solo_activos=True), LIMITE_TICKETS_TECNICO
        )
        faltantes = {t.dispositivo.tipo.tdi_nombre for t in activos if t.dispositivo.tdi_id not in nuevas}
        if faltantes:
            raise ReglaNegocioError(
                f"Tiene tickets activos de {', '.join(sorted(faltantes))}; reasígnalos antes de quitar la especialidad.",
                "ESPECIALIDAD_EN_USO",
                "especialidades",
            )

    async def guardar_foto(
        self, usr_id: int, contenido: bytes, almacenamiento: Almacenamiento
    ) -> TecnicoSalida:
        tecnico = await self._tecnico(usr_id)
        datos, _, extension = preparar_imagen(contenido)
        tecnico.usr_foto_clave = await almacenamiento.guardar("usuarios", datos, extension)
        return await self._salida(tecnico)

    async def cambiar_estado(self, usr_id: int, estado: EstadoRegistro) -> TecnicoSalida:
        tecnico = await self._tecnico(usr_id)
        if estado != EstadoRegistro.ACTIVO:
            activos = (await self.usuarios.tickets_activos_por_tecnico([usr_id])).get(usr_id, 0)
            if activos:
                accion = "desactivarlo" if estado == EstadoRegistro.INACTIVO else "eliminar su acceso"
                raise ReglaNegocioError(
                    f"Reasigna o finaliza sus {activos} tickets activos antes de {accion}.",
                    "TECNICO_CON_TICKETS",
                )
        tecnico.usr_estado = estado
        return await self._salida(tecnico)

    async def tickets_activos(self, usr_id: int) -> list[TicketFila]:
        await self._tecnico(usr_id)
        filtro = FiltroTickets(tecnico_id=usr_id, solo_activos=True)
        return [ticket_fila(t) for t in await self.tickets.listar(filtro, LIMITE_TICKETS_TECNICO)]

    async def disponibles(self, tdi_id: int, actor: Actor) -> list[TecnicoDisponibleSalida]:
        tecnicos = await self.usuarios.tecnicos_con_especialidad(tdi_id)
        activos = await self.usuarios.tickets_activos_por_tecnico([t.usr_id for t in tecnicos])
        return [
            TecnicoDisponibleSalida(
                id=t.usr_id,
                nombre=t.nombre_corto,
                tickets_activos=activos.get(t.usr_id, 0),
                es_usted=t.usr_id == actor.id,
            )
            for t in tecnicos
        ]

    async def reasignar(self, codigo: str, tecnico_id: int) -> Ticket:
        """RF-06: solo tickets activos y a un tecnico activo con la especialidad del equipo."""
        ticket = await self.tickets.por_codigo(codigo)
        if ticket is None:
            raise NoEncontradoError("No encontramos ese ticket.")
        if ticket.tkt_estado_reparacion in ESTADOS_FINALES:
            raise ReglaNegocioError("Solo se reasignan tickets activos.", "TICKET_FINALIZADO")
        if ticket.usr_id_tecnico == tecnico_id:
            raise ReglaNegocioError("Ese técnico ya es el responsable.", "MISMO_TECNICO", "tecnico_id")
        nuevo = await self.usuarios.por_id(tecnico_id)
        if (
            nuevo is None
            or nuevo.usr_estado != EstadoRegistro.ACTIVO
            or not await self.usuarios.tiene_especialidad(tecnico_id, ticket.dispositivo.tdi_id)
        ):
            raise ReglaNegocioError(
                "El técnico debe estar activo y tener la especialidad del equipo.",
                "TECNICO_NO_VALIDO",
                "tecnico_id",
            )
        ticket.usr_id_tecnico = tecnico_id
        await self.s.flush()
        await self.s.refresh(ticket, ["tecnico"])
        await self.avisos.avisar_usuario(tecnico_id, ticket.tkt_id, TipoNotificacionUsuario.TICKET_ASIGNADO)
        return ticket
