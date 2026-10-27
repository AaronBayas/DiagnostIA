from sqlalchemy import BigInteger, FetchedValue, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaOpcional, FechaServidor, IdPk
from app.domain.enums import EstadoRegistro, TipoNotificacionUsuario
from app.models._tipos import ESTADO_REGISTRO, TIPO_NOTIFICACION_USUARIO


class NotificacionUsuario(Base):
    """TRA_NOTIFICACIONES_USUARIO: avisos internos para administradores y tecnicos."""

    __tablename__ = "tra_notificaciones_usuario"

    nus_id: Mapped[IdPk]
    usr_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("mae_usuarios.usr_id"))
    tkt_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("tra_tickets_servicio.tkt_id"))
    nus_tipo: Mapped[TipoNotificacionUsuario] = mapped_column(TIPO_NOTIFICACION_USUARIO)
    nus_fecha_lectura: Mapped[FechaOpcional]
    nus_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    nus_fecha_creacion: Mapped[FechaServidor]
