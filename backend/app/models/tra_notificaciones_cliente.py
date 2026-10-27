from sqlalchemy import BigInteger, FetchedValue, ForeignKey, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaOpcional, FechaServidor, IdPk
from app.domain.enums import CanalNotificacion, EstadoEnvio, EstadoRegistro, TipoNotificacionCliente
from app.models._tipos import CANAL_NOTIFICACION, ESTADO_ENVIO, ESTADO_REGISTRO, TIPO_NOTIFICACION_CLIENTE


class NotificacionCliente(Base):
    """TRA_NOTIFICACIONES_CLIENTE: avisos al cliente por WhatsApp y correo (outbox)."""

    __tablename__ = "tra_notificaciones_cliente"

    ncl_id: Mapped[IdPk]
    tkt_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("tra_tickets_servicio.tkt_id"))
    het_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("his_estados_ticket.het_id"))
    ort_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("tra_ordenes_trabajo.ort_id"))
    cin_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("tra_confirmaciones_ingreso.cin_id"))
    ncl_canal: Mapped[CanalNotificacion] = mapped_column(CANAL_NOTIFICACION)
    ncl_tipo: Mapped[TipoNotificacionCliente] = mapped_column(TIPO_NOTIFICACION_CLIENTE)
    ncl_destinatario: Mapped[str] = mapped_column(String(255))
    ncl_estado_envio: Mapped[EstadoEnvio] = mapped_column(ESTADO_ENVIO, server_default=FetchedValue())
    ncl_id_mensaje_proveedor: Mapped[str | None] = mapped_column(String(120))
    ncl_intentos: Mapped[int] = mapped_column(SmallInteger, server_default=FetchedValue())
    ncl_mensaje_error: Mapped[str | None] = mapped_column(Text)
    ncl_fecha_envio: Mapped[FechaOpcional]
    ncl_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    ncl_fecha_creacion: Mapped[FechaServidor]
    ncl_fecha_actualizacion: Mapped[FechaServidor]
