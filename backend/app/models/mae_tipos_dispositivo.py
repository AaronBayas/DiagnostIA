from sqlalchemy import FetchedValue, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaServidor, IdPk
from app.domain.enums import EstadoRegistro
from app.models._tipos import ESTADO_REGISTRO


class TipoDispositivo(Base):
    """MAE_TIPOS_DISPOSITIVO: catalogo de tipos de equipo."""

    __tablename__ = "mae_tipos_dispositivo"

    tdi_id: Mapped[IdPk]
    tdi_nombre: Mapped[str] = mapped_column(String(50))
    tdi_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    tdi_fecha_creacion: Mapped[FechaServidor]
    tdi_fecha_actualizacion: Mapped[FechaServidor]
