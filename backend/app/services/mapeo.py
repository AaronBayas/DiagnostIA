"""Conversion de modelos ORM a DTO de salida (sin reglas de negocio)."""

import hashlib
from decimal import Decimal
from typing import Any, Literal

from pydantic import ValidationError

from app.domain.enums import NOMBRES_ESTADO, EstadoReparacion, TipoNotificacionUsuario
from app.domain.valores import enmascarar_correo, enmascarar_telefono, total_linea, total_orden
from app.models import (
    DiagnosticoIA,
    ImagenTicket,
    NotificacionCliente,
    NotificacionUsuario,
    OrdenTrabajo,
    ReferenciaDiagnostico,
    Ticket,
    TipoDispositivo,
    Usuario,
)
from app.schemas.comun import TipoSalida, UsuarioResumen
from app.schemas.tickets import (
    DetalleIASalida,
    DiagnosticoIASalida,
    FotoSalida,
    LineaSalida,
    NotificacionClienteSalida,
    NotificacionUsuarioSalida,
    OrdenSalida,
    ReferenciaSalida,
    TicketFila,
)

PREFIJO_API = "/api/v1"


def url_foto_usuario(usuario: Usuario) -> str | None:
    if not usuario.usr_foto_clave:
        return None
    version = hashlib.sha1(usuario.usr_foto_clave.encode(), usedforsecurity=False).hexdigest()[:8]
    return f"{PREFIJO_API}/archivos/usuarios/{usuario.usr_id}/foto?v={version}"


def usuario_resumen(usuario: Usuario) -> UsuarioResumen:
    return UsuarioResumen(id=usuario.usr_id, nombre=usuario.nombre_corto, foto_url=url_foto_usuario(usuario))


def tipo_salida(tipo: TipoDispositivo) -> TipoSalida:
    return TipoSalida(id=tipo.tdi_id, nombre=tipo.tdi_nombre)


def ticket_fila(ticket: Ticket) -> TicketFila:
    dispositivo = ticket.dispositivo
    return TicketFila(
        codigo=ticket.tkt_codigo_seguimiento,
        estado=ticket.tkt_estado_reparacion,
        cliente=ticket.cliente.cli_nombre_completo,
        equipo=dispositivo.descripcion,
        tipo=dispositivo.tipo.tdi_nombre,
        serial=dispositivo.dis_numero_serie,
        tecnico=usuario_resumen(ticket.tecnico),
        fecha_ingreso=ticket.tkt_fecha_creacion,
    )


def foto_salida(codigo: str, imagen: ImagenTicket) -> FotoSalida:
    return FotoSalida(
        posicion=imagen.img_posicion,
        zona=imagen.img_zona_equipo,
        url=f"{PREFIJO_API}/tecnico/tickets/{codigo}/fotos/{imagen.img_posicion}",
    )


def nivel_confianza(confianza: Decimal | None) -> Literal["ALTA", "MEDIA", "BAJA"] | None:
    """RN-20: Alta (>= 0,75), Media (0,45-0,74), Baja (< 0,45)."""
    if confianza is None:
        return None
    if confianza >= Decimal("0.75"):
        return "ALTA"
    return "MEDIA" if confianza >= Decimal("0.45") else "BAJA"


def detalle_ia(respuesta: dict[str, Any] | None) -> DetalleIASalida | None:
    """Detalle estructurado de la respuesta guardada; None en los analisis anteriores a la v1.3."""
    if not respuesta or "pasos" not in respuesta:
        return None
    try:
        return DetalleIASalida.model_validate(respuesta)
    except ValidationError:
        return None


def diagnostico_ia_salida(
    d: DiagnosticoIA,
    referencias: list[ReferenciaDiagnostico],
    imagenes: list[ImagenTicket],
    nombres: dict[int, str],
) -> DiagnosticoIASalida:
    return DiagnosticoIASalida(
        id=d.dia_id,
        tipo=d.dia_tipo_analisis,
        estado=d.dia_estado_solicitud,
        modelo=d.dia_modelo,
        danio=d.dia_danio_sugerido,
        procedimiento=d.dia_procedimiento_sugerido,
        detalle=detalle_ia(d.dia_respuesta_json),
        confianza=float(d.dia_confianza) if d.dia_confianza is not None else None,
        nivel_confianza=nivel_confianza(d.dia_confianza),
        referencias=[
            ReferenciaSalida(tipo=r.ref_tipo, titulo=r.ref_titulo, url=r.ref_url, fuente=r.ref_fuente)
            for r in referencias
        ],
        mensaje_error=d.dia_mensaje_error,
        imagenes=[i.img_posicion for i in imagenes],
        validacion=d.dia_estado_validacion,
        validado_por=nombres.get(d.usr_id_valida) if d.usr_id_valida else None,
        fecha_validacion=d.dia_fecha_validacion,
        solicitado_por=nombres.get(d.usr_id_solicita, ""),
        fecha=d.dia_fecha_creacion,
        latencia_ms=d.dia_latencia_ms,
    )


def total_de(orden: OrdenTrabajo) -> Decimal:
    return total_orden((linea.odt_cantidad, linea.odt_precio_unitario) for linea in orden.lineas)


def orden_salida(orden: OrdenTrabajo) -> OrdenSalida:
    return OrdenSalida(
        id=orden.ort_id,
        numero=orden.ort_numero,
        version=orden.ort_version,
        estado=orden.ort_estado_orden,
        cliente=orden.ort_nombre_cliente,
        identificacion=orden.ort_identificacion_cliente,
        fecha_creacion=orden.ort_fecha_creacion,
        fecha_envio=orden.ort_fecha_envio,
        fecha_respuesta=orden.ort_fecha_respuesta,
        costo_revision=orden.ort_costo_revision,
        total=total_de(orden),
        danio_reportado=orden.ort_danio_reportado,
        danio_encontrado=orden.ort_danio_encontrado,
        lineas=[
            LineaSalida(
                id=linea.odt_id,
                tipo=linea.odt_tipo_item,
                descripcion=linea.odt_descripcion,
                cantidad=linea.odt_cantidad,
                precio_unitario=linea.odt_precio_unitario,
                total=total_linea(linea.odt_cantidad, linea.odt_precio_unitario),
            )
            for linea in orden.lineas
        ],
    )


def notificacion_cliente_salida(aviso: NotificacionCliente) -> NotificacionClienteSalida:
    destinatario = (
        enmascarar_correo(aviso.ncl_destinatario)
        if "@" in aviso.ncl_destinatario
        else enmascarar_telefono(aviso.ncl_destinatario)
    )
    return NotificacionClienteSalida(
        id=aviso.ncl_id,
        canal=aviso.ncl_canal,
        tipo=aviso.ncl_tipo,
        destinatario=destinatario,
        estado=aviso.ncl_estado_envio,
        intentos=aviso.ncl_intentos,
        mensaje_error=aviso.ncl_mensaje_error,
        fecha=aviso.ncl_fecha_creacion,
        fecha_envio=aviso.ncl_fecha_envio,
    )


TEXTOS_AVISO_INTERNO = {
    TipoNotificacionUsuario.TICKET_CREADO: "Nuevo ingreso registrado",
    TipoNotificacionUsuario.TICKET_ASIGNADO: "Te asignaron un ticket",
    TipoNotificacionUsuario.TICKET_FINALIZADO: "Ticket finalizado: equipo listo",
    TipoNotificacionUsuario.TICKET_CANCELADO: "Ticket cancelado por rechazo de la orden",
    TipoNotificacionUsuario.ORDEN_TRABAJO_ACEPTADA: "El cliente aceptó la orden de trabajo",
    TipoNotificacionUsuario.ORDEN_TRABAJO_RECHAZADA: "El cliente rechazó la orden de trabajo",
}


def notificacion_usuario_salida(aviso: NotificacionUsuario, codigo: str) -> NotificacionUsuarioSalida:
    return NotificacionUsuarioSalida(
        id=aviso.nus_id,
        tipo=aviso.nus_tipo,
        mensaje=f"{TEXTOS_AVISO_INTERNO[aviso.nus_tipo]} · {codigo}",
        codigo=codigo,
        leida=aviso.nus_fecha_lectura is not None,
        fecha=aviso.nus_fecha_creacion,
    )


def nombre_estado(estado: str) -> str:
    return NOMBRES_ESTADO.get(EstadoReparacion(estado), estado)
