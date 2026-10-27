from sqlalchemy import BigInteger, FetchedValue, ForeignKey, Integer, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaServidor, IdPk
from app.domain.enums import EstadoRegistro
from app.models._tipos import ESTADO_REGISTRO


class ImagenTicket(Base):
    """TRA_IMAGENES_TICKET: fotos del dano (1 a 3 por ticket)."""

    __tablename__ = "tra_imagenes_ticket"

    img_id: Mapped[IdPk]
    tkt_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("tra_tickets_servicio.tkt_id"))
    usr_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("mae_usuarios.usr_id"))
    img_posicion: Mapped[int] = mapped_column(SmallInteger)
    img_clave_almacenamiento: Mapped[str] = mapped_column(String(500))
    img_tipo_mime: Mapped[str] = mapped_column(String(50))
    img_tamano_bytes: Mapped[int] = mapped_column(Integer)
    img_zona_equipo: Mapped[str | None] = mapped_column(String(100))
    img_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    img_fecha_creacion: Mapped[FechaServidor]
    img_fecha_actualizacion: Mapped[FechaServidor]
