"""Tipos ENUM de PostgreSQL ya creados por el SQL de la seccion 8 (no se vuelven a crear)."""

from app.db.base import tipo_enum
from app.domain import enums as e

ESTADO_REGISTRO = tipo_enum(e.EstadoRegistro, "estado_registro")
ROL_USUARIO = tipo_enum(e.RolUsuario, "rol_usuario")
ESTADO_REPARACION = tipo_enum(e.EstadoReparacion, "estado_reparacion")
ESTADO_SOLICITUD_IA = tipo_enum(e.EstadoSolicitudIA, "estado_solicitud_ia")
TIPO_ANALISIS_IA = tipo_enum(e.TipoAnalisisIA, "tipo_analisis_ia")
ESTADO_VALIDACION = tipo_enum(e.EstadoValidacion, "estado_validacion")
CANAL_NOTIFICACION = tipo_enum(e.CanalNotificacion, "canal_notificacion")
TIPO_NOTIFICACION_CLIENTE = tipo_enum(e.TipoNotificacionCliente, "tipo_notificacion_cliente")
ESTADO_ENVIO = tipo_enum(e.EstadoEnvio, "estado_envio")
TIPO_NOTIFICACION_USUARIO = tipo_enum(e.TipoNotificacionUsuario, "tipo_notificacion_usuario")
TIPO_REFERENCIA = tipo_enum(e.TipoReferencia, "tipo_referencia")
TIPO_ITEM_ORDEN = tipo_enum(e.TipoItemOrden, "tipo_item_orden")
ESTADO_ORDEN_TRABAJO = tipo_enum(e.EstadoOrdenTrabajo, "estado_orden_trabajo")
ESTADO_CONFIRMACION = tipo_enum(e.EstadoConfirmacion, "estado_confirmacion")
