from decimal import Decimal

from sqlalchemy import BigInteger, FetchedValue, ForeignKey, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaServidor, IdPk
from app.domain.enums import EstadoRegistro, TipoItemOrden
from app.models._tipos import ESTADO_REGISTRO, TIPO_ITEM_ORDEN


class LineaOrdenTrabajo(Base):
    """TRA_ORDENES_TRABAJO_DETALLE: lineas de cada version."""

    __tablename__ = "tra_ordenes_trabajo_detalle"

    odt_id: Mapped[IdPk]
    ort_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("tra_ordenes_trabajo.ort_id"))
    odt_tipo_item: Mapped[TipoItemOrden] = mapped_column(TIPO_ITEM_ORDEN)
    odt_descripcion: Mapped[str] = mapped_column(String(255))
    odt_cantidad: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    odt_precio_unitario: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    odt_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    odt_fecha_creacion: Mapped[FechaServidor]
    odt_fecha_actualizacion: Mapped[FechaServidor]
