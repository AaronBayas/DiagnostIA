"""Avisos al cliente (outbox) y avisos internos (RN-24, RN-25, CU-12)."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.messaging.plantillas import ContextoMensaje, Seccion, construir_mensaje
from app.adapters.messaging.puerto import CanalMensajes, ErrorEnvio
from app.core.config import Configuracion
from app.core.errores import NoEncontradoError, ReglaNegocioError
from app.core.registro import obtener_logger
from app.core.reloj import ahora, formatear_fecha_hora
from app.domain.enums import (
    FRASES_ESTADO,
    NOMBRES_ESTADO,
    CanalNotificacion,
    EstadoEnvio,
    EstadoReparacion,
    TipoNotificacionCliente,
    TipoNotificacionUsuario,
)
from app.domain.valores import enmascarar_serial, formatear_dinero
from app.models import ConfiguracionTaller, HistorialEstado, NotificacionCliente, NotificacionUsuario, Ticket
from app.repositories.catalogos import CatalogosRepositorio
from app.repositories.notificaciones import NotificacionesClienteRepositorio, NotificacionesUsuarioRepositorio
from app.repositories.ordenes import OrdenesRepositorio
from app.repositories.tickets import FechasEstimadasRepositorio, TicketsRepositorio
from app.repositories.usuarios import UsuariosRepositorio
from app.services.mapeo import total_de

_log = obtener_logger("avisos")
MAX_REINTENTOS = 3


def destinatario(ticket: Ticket, canal: CanalNotificacion) -> str:
    return ticket.cliente.cli_telefono if canal == CanalNotificacion.WHATSAPP else ticket.cliente.cli_correo


def contexto_base(cfg: ConfiguracionTaller, url_publica: str, nombre: str) -> ContextoMensaje:
    return ContextoMensaje(
        negocio=cfg.cfg_nombre_negocio,
        nombre=nombre.split()[0],
        url_publica=url_publica.rstrip("/"),
        direccion=cfg.cfg_direccion or "",
        telefono_negocio=cfg.cfg_telefono_contacto,
    )


def secciones_danio(reportado: str | None, encontrado: str | None) -> list[Seccion]:
    """Danio del equipo en el correo de la orden de trabajo (el reportado y, si hubo, el encontrado)."""
    if not reportado and not encontrado:
        return []
    filas = [("Reportado al ingreso", reportado or "No indicado")]
    filas.append(
        ("Encontrado en la revisión", encontrado)
        if encontrado
        else ("Resultado de la revisión", "Se confirmó el daño reportado")
    )
    return [("Daño de tu equipo", filas)]


class AvisosServicio:
    def __init__(self, sesion: AsyncSession, configuracion: Configuracion) -> None:
        self.s = sesion
        self.cfg_app = configuracion
        self.clientes_repo = NotificacionesClienteRepositorio(sesion)
        self.internos_repo = NotificacionesUsuarioRepositorio(sesion)
        self.usuarios = UsuariosRepositorio(sesion)

    # ----- Encolado (patron outbox: misma transaccion que el cambio de negocio) -----

    async def encolar(
        self,
        ticket: Ticket,
        tipo: TipoNotificacionCliente,
        canales: tuple[CanalNotificacion, ...],
        historial: HistorialEstado | None = None,
        ort_id: int | None = None,
    ) -> list[NotificacionCliente]:
        avisos = []
        for canal in canales:
            aviso = NotificacionCliente(
                tkt_id=ticket.tkt_id,
                het_id=historial.het_id if historial else None,
                ort_id=ort_id,
                ncl_canal=canal,
                ncl_tipo=tipo,
                ncl_destinatario=destinatario(ticket, canal),
            )
            avisos.append(await self.clientes_repo.agregar(aviso))
        return avisos

    async def avisar_administradores(self, tkt_id: int, tipo: TipoNotificacionUsuario) -> None:
        admins = await self.usuarios.administradores_activos()
        await self.internos_repo.agregar_varias(
            [NotificacionUsuario(usr_id=a.usr_id, tkt_id=tkt_id, nus_tipo=tipo) for a in admins]
        )

    async def avisar_usuario(self, usr_id: int, tkt_id: int, tipo: TipoNotificacionUsuario) -> None:
        await self.internos_repo.agregar_varias(
            [NotificacionUsuario(usr_id=usr_id, tkt_id=tkt_id, nus_tipo=tipo)]
        )

    # ----- Envio -----

    async def construir_contexto(self, aviso: NotificacionCliente) -> ContextoMensaje:
        catalogos = CatalogosRepositorio(self.s)
        cfg = await catalogos.configuracion()
        ticket = await TicketsRepositorio(self.s).por_id(aviso.tkt_id or 0)
        if ticket is None:
            raise NoEncontradoError("El aviso no tiene ticket.")
        dispositivo = ticket.dispositivo
        c = contexto_base(cfg, self.cfg_app.app_url_publica, ticket.cliente.cli_nombre_completo)
        c.tipo, c.marca, c.codigo = (
            dispositivo.tipo.tdi_nombre.lower(),
            dispositivo.marca.mar_nombre,
            ticket.tkt_codigo_seguimiento,
        )
        estado = ticket.tkt_estado_reparacion
        if aviso.het_id:
            historial = await self.s.get(HistorialEstado, aviso.het_id)
            estado = historial.het_estado_reparacion if historial else estado
        c.estado, c.frase_estado = NOMBRES_ESTADO[estado], FRASES_ESTADO[estado]
        if aviso.ort_id:
            orden = await OrdenesRepositorio(self.s).por_id(aviso.ort_id)
            if orden:
                c.version, c.total = orden.ort_version, formatear_dinero(total_de(orden))
                c.costo_revision = formatear_dinero(orden.ort_costo_revision)
                c.secciones = secciones_danio(orden.ort_danio_reportado, orden.ort_danio_encontrado)
        if aviso.ncl_tipo == TipoNotificacionCliente.ORDEN_SERVICIO:
            c.secciones = await self._secciones_ingreso(ticket)
        if aviso.ncl_tipo == TipoNotificacionCliente.ORDEN_TRABAJO_ENVIADA:
            c.terminos = (await catalogos.terminos_vigentes()).tyc_contenido
        if aviso.ncl_tipo == TipoNotificacionCliente.AVISO_FINALIZACION:
            c.secciones = [
                (
                    "Detalles de tu equipo",
                    [
                        ("Código de seguimiento", c.codigo),
                        ("Equipo", dispositivo.descripcion),
                        ("Estado", c.estado),
                        ("Color", dispositivo.dis_color or "No indicado"),
                        ("Serial", enmascarar_serial(dispositivo.dis_numero_serie) or "No registrado"),
                    ],
                )
            ]
        return c

    async def _secciones_ingreso(self, ticket: Ticket) -> list[Seccion]:
        d = ticket.dispositivo
        fechas = await FechasEstimadasRepositorio(self.s).del_ticket(ticket.tkt_id)
        orden = {e: i for i, e in enumerate(EstadoReparacion)}
        return [
            (
                "Tu equipo",
                [
                    ("Equipo", d.descripcion),
                    ("Color", d.dis_color or "No indicado"),
                    ("Serial", enmascarar_serial(d.dis_numero_serie) or "No registrado"),
                    ("Ingreso", formatear_fecha_hora(ticket.tkt_fecha_creacion)),
                ],
            ),
            (
                "Lo que nos contaste",
                [
                    ("Síntomas", ticket.tkt_sintomas_reportados),
                    ("Estado físico", ticket.tkt_condicion_recepcion or "Sin observaciones"),
                    ("Accesorios", ticket.tkt_accesorios_recibidos or "Ninguno"),
                ],
            ),
            (
                "Fechas estimadas",
                [
                    (NOMBRES_ESTADO[f.fes_estado_reparacion], formatear_fecha_hora(f.fes_fecha_estimada))
                    for f in sorted(fechas, key=lambda f: orden[f.fes_estado_reparacion])
                ],
            ),
        ]

    async def enviar(
        self, aviso: NotificacionCliente, canales: dict[CanalNotificacion, CanalMensajes]
    ) -> None:
        """Intenta un envio y deja el resultado en la fila (ENVIADO o FALLIDO con el motivo)."""
        aviso.ncl_intentos += 1
        try:
            mensaje = construir_mensaje(aviso.ncl_tipo, aviso.ncl_canal, await self.construir_contexto(aviso))
            aviso.ncl_id_mensaje_proveedor = await canales[aviso.ncl_canal].enviar(
                aviso.ncl_destinatario, mensaje
            )
        except ErrorEnvio as error:
            aviso.ncl_estado_envio, aviso.ncl_mensaje_error = EstadoEnvio.FALLIDO, str(error)
            _log.warning("Aviso %s fallido (intento %s): %s", aviso.ncl_id, aviso.ncl_intentos, error)
            return
        aviso.ncl_estado_envio, aviso.ncl_mensaje_error, aviso.ncl_fecha_envio = (
            EstadoEnvio.ENVIADO,
            None,
            ahora(),
        )

    async def reintentar(
        self,
        ncl_id: int,
        tkt_ids_permitidos: set[int] | None,
        canales: dict[CanalNotificacion, CanalMensajes],
    ) -> NotificacionCliente:
        aviso = await self.clientes_repo.por_id(ncl_id)
        if aviso is None or (tkt_ids_permitidos is not None and aviso.tkt_id not in tkt_ids_permitidos):
            raise NoEncontradoError("No encontramos ese aviso.")
        if aviso.ncl_estado_envio != EstadoEnvio.FALLIDO:
            raise ReglaNegocioError("Solo se reintentan los avisos fallidos.", "AVISO_NO_FALLIDO")
        if aviso.ncl_tipo == TipoNotificacionCliente.CONFIRMACION_INGRESO:
            raise ReglaNegocioError(
                "Reenvía la confirmación desde el formulario de ingreso.", "AVISO_CONFIRMACION"
            )
        await self.enviar(aviso, canales)
        return aviso

    async def procesar_cola(self, canales: dict[CanalNotificacion, CanalMensajes]) -> int:
        """Trabajador: envia pendientes y reintenta fallidos (hasta 3 reintentos: 1, 5 y 15 min)."""
        avisos = await self.clientes_repo.listos_para_enviar(ahora())
        for aviso in avisos:
            if aviso.ncl_intentos > MAX_REINTENTOS:
                continue
            await self.enviar(aviso, canales)
        return len(avisos)
