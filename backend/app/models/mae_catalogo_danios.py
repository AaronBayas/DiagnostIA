from sqlalchemy import BigInteger, FetchedValue, ForeignKey, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaServidor, IdPk
from app.domain.enums import EstadoRegistro
from app.models._tipos import ESTADO_REGISTRO


class CatalogoDanio(Base):
    """MAE_CATALOGO_DANIOS: danios comunes de cada tipo de equipo (migracion 0004)."""

    __tablename__ = "mae_catalogo_danios"

    cda_id: Mapped[IdPk]
    tdi_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("mae_tipos_dispositivo.tdi_id"))
    cda_nombre: Mapped[str] = mapped_column(String(120))
    cda_orden: Mapped[int] = mapped_column(SmallInteger, server_default=FetchedValue())
    cda_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    cda_fecha_creacion: Mapped[FechaServidor]
    cda_fecha_actualizacion: Mapped[FechaServidor]
