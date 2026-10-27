from sqlalchemy import BigInteger, FetchedValue, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaServidor
from app.domain.enums import EstadoRegistro
from app.models._tipos import ESTADO_REGISTRO


class DiagnosticoIAImagen(Base):
    """TRA_DIAGNOSTICOS_IA_IMAGENES: fotos usadas por cada analisis."""

    __tablename__ = "tra_diagnosticos_ia_imagenes"

    dia_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("tra_diagnosticos_ia.dia_id"), primary_key=True
    )
    img_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("tra_imagenes_ticket.img_id"), primary_key=True
    )
    dii_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    dii_fecha_creacion: Mapped[FechaServidor]
