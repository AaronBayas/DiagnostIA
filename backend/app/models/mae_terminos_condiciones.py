from datetime import datetime

from sqlalchemy import DateTime, FetchedValue, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaServidor, IdPk
from app.domain.enums import EstadoRegistro
from app.models._tipos import ESTADO_REGISTRO


class TerminosCondiciones(Base):
    """MAE_TERMINOS_CONDICIONES: versiones de los terminos y condiciones."""

    __tablename__ = "mae_terminos_condiciones"

    tyc_id: Mapped[IdPk]
    tyc_version: Mapped[str] = mapped_column(String(10))
    tyc_contenido: Mapped[str] = mapped_column(Text)
    tyc_fecha_vigencia: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    tyc_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    tyc_fecha_creacion: Mapped[FechaServidor]
    tyc_fecha_actualizacion: Mapped[FechaServidor]
