from sqlalchemy import FetchedValue, Integer, LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaServidor, IdPk
from app.domain.enums import EstadoRegistro
from app.models._tipos import ESTADO_REGISTRO


class ArchivoAlmacenamiento(Base):
    """TRA_ARCHIVOS_ALMACENAMIENTO: archivos y fotos en la nube (migracion 0005)."""

    __tablename__ = "tra_archivos_almacenamiento"

    arc_id: Mapped[IdPk]
    arc_clave: Mapped[str] = mapped_column(String(500), unique=True, index=True)
    arc_contenido: Mapped[bytes] = mapped_column(LargeBinary)
    arc_tamano_bytes: Mapped[int] = mapped_column(Integer)
    arc_tipo_mime: Mapped[str] = mapped_column(String(100))
    arc_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    arc_fecha_creacion: Mapped[FechaServidor]
    arc_fecha_actualizacion: Mapped[FechaServidor]

