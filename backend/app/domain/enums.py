"""Enumeraciones del dominio; reflejan los 14 tipos ENUM de PostgreSQL."""

from enum import StrEnum


class EstadoRegistro(StrEnum):
    ACTIVO = "ACTIVO"
    INACTIVO = "INACTIVO"
    ELIMINADO = "ELIMINADO"


class RolUsuario(StrEnum):
    ADMINISTRADOR = "ADMINISTRADOR"
    TECNICO = "TECNICO"


class EstadoReparacion(StrEnum):
    RECIBIDO = "RECIBIDO"
    DIAGNOSTICO = "DIAGNOSTICO"
    EN_REPARACION = "EN_REPARACION"
    PRUEBAS = "PRUEBAS"
    LISTO = "LISTO"
    CANCELADO = "CANCELADO"


class EstadoSolicitudIA(StrEnum):
    PENDIENTE = "PENDIENTE"
    COMPLETADA = "COMPLETADA"
    FALLIDA = "FALLIDA"


class TipoAnalisisIA(StrEnum):
    IMAGEN = "IMAGEN"
    RECEPCION = "RECEPCION"


class EstadoValidacion(StrEnum):
    PENDIENTE = "PENDIENTE"
    APROBADO = "APROBADO"
    AJUSTADO = "AJUSTADO"
    RECHAZADO = "RECHAZADO"


class CanalNotificacion(StrEnum):
    WHATSAPP = "WHATSAPP"
    CORREO = "CORREO"


class TipoNotificacionCliente(StrEnum):
    CONFIRMACION_INGRESO = "CONFIRMACION_INGRESO"
    ORDEN_SERVICIO = "ORDEN_SERVICIO"
    CAMBIO_ESTADO = "CAMBIO_ESTADO"
    ORDEN_TRABAJO_ENVIADA = "ORDEN_TRABAJO_ENVIADA"
    AVISO_FINALIZACION = "AVISO_FINALIZACION"


class EstadoEnvio(StrEnum):
    PENDIENTE = "PENDIENTE"
    ENVIADO = "ENVIADO"
    ENTREGADO = "ENTREGADO"
    FALLIDO = "FALLIDO"


class TipoNotificacionUsuario(StrEnum):
    TICKET_CREADO = "TICKET_CREADO"
    TICKET_ASIGNADO = "TICKET_ASIGNADO"
    TICKET_FINALIZADO = "TICKET_FINALIZADO"
    TICKET_CANCELADO = "TICKET_CANCELADO"
    ORDEN_TRABAJO_ACEPTADA = "ORDEN_TRABAJO_ACEPTADA"
    ORDEN_TRABAJO_RECHAZADA = "ORDEN_TRABAJO_RECHAZADA"


class TipoReferencia(StrEnum):
    VIDEO = "VIDEO"
    ARTICULO = "ARTICULO"


class TipoItemOrden(StrEnum):
    MANO_OBRA = "MANO_OBRA"
    REPUESTO = "REPUESTO"
    OTRO = "OTRO"


class EstadoOrdenTrabajo(StrEnum):
    BORRADOR = "BORRADOR"
    ENVIADA = "ENVIADA"
    ACEPTADA = "ACEPTADA"
    RECHAZADA = "RECHAZADA"
    REEMPLAZADA = "REEMPLAZADA"


class EstadoConfirmacion(StrEnum):
    PENDIENTE = "PENDIENTE"
    ACEPTADA = "ACEPTADA"
    EXPIRADA = "EXPIRADA"
    ANULADA = "ANULADA"


NOMBRES_ESTADO = {
    EstadoReparacion.RECIBIDO: "Recibido",
    EstadoReparacion.DIAGNOSTICO: "Diagnóstico",
    EstadoReparacion.EN_REPARACION: "En reparación",
    EstadoReparacion.PRUEBAS: "Pruebas",
    EstadoReparacion.LISTO: "Listo",
    EstadoReparacion.CANCELADO: "Cancelado",
}

FRASES_ESTADO = {
    EstadoReparacion.RECIBIDO: "Recibimos tu equipo.",
    EstadoReparacion.DIAGNOSTICO: "Estamos identificando la falla.",
    EstadoReparacion.EN_REPARACION: "Tu equipo está en reparación.",
    EstadoReparacion.PRUEBAS: "Estamos haciendo las pruebas finales.",
    EstadoReparacion.LISTO: "Tu equipo está listo para retirar.",
    EstadoReparacion.CANCELADO: "Tu reparación fue cancelada.",
}
