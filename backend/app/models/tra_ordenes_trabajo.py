from decimal import Decimal

from sqlalchemy import BigInteger, FetchedValue, ForeignKey, Numeric, SmallInteger, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, FechaOpcional, FechaServidor, IdPk
from app.domain.enums import EstadoOrdenTrabajo, EstadoRegistro
from app.models._tipos import ESTADO_ORDEN_TRABAJO, ESTADO_REGISTRO
from app.models.tra_ordenes_trabajo_detalle import LineaOrdenTrabajo


class OrdenTrabajo(Base):
    """TRA_ORDENES_TRABAJO: versiones de la orden de trabajo (sin IVA, sin validez tributaria)."""

    __tablename__ = "tra_ordenes_trabajo"

    ort_id: Mapped[IdPk]
    tkt_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("tra_tickets_servicio.tkt_id"))
    ort_version: Mapped[int] = mapped_column(SmallInteger)
    ort_numero: Mapped[str] = mapped_column(String(20), server_default=FetchedValue())
    usr_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("mae_usuarios.usr_id"))
    ort_nombre_cliente: Mapped[str] = mapped_column(String(150))
    ort_identificacion_cliente: Mapped[str | None] = mapped_column(String(13))
    ort_estado_orden: Mapped[EstadoOrdenTrabajo] = mapped_column(
        ESTADO_ORDEN_TRABAJO, server_default=FetchedValue()
    )
    ort_fecha_envio: Mapped[FechaOpcional]
    ort_fecha_respuesta: Mapped[FechaOpcional]
    ort_notas: Mapped[str | None] = mapped_column(Text)
    # Danio (migracion 0004): copia del reportado al ingreso y el encontrado en la revision, si fue otro
    ort_danio_reportado: Mapped[str | None] = mapped_column(String(255))
    ort_danio_encontrado: Mapped[str | None] = mapped_column(Text)
    ort_costo_revision: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), server_default=FetchedValue(), server_onupdate=FetchedValue()
    )
    ort_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    ort_fecha_creacion: Mapped[FechaServidor]
    ort_fecha_actualizacion: Mapped[FechaServidor]

    lineas: Mapped[list[LineaOrdenTrabajo]] = relationship(
        lazy="selectin",
        order_by="LineaOrdenTrabajo.odt_id",
        primaryjoin="and_(OrdenTrabajo.ort_id == LineaOrdenTrabajo.ort_id, LineaOrdenTrabajo.odt_estado == 'ACTIVO')",
        viewonly=True,
    )
