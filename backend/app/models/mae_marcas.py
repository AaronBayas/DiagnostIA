from sqlalchemy import FetchedValue, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaServidor, IdPk
from app.domain.enums import EstadoRegistro
from app.models._tipos import ESTADO_REGISTRO


class Marca(Base):
    """MAE_MARCAS: catalogo de marcas."""

    __tablename__ = "mae_marcas"

    mar_id: Mapped[IdPk]
    mar_nombre: Mapped[str] = mapped_column(String(80))
    mar_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    mar_fecha_creacion: Mapped[FechaServidor]
    mar_fecha_actualizacion: Mapped[FechaServidor]
