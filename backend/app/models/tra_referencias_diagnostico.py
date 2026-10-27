from sqlalchemy import BigInteger, FetchedValue, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaServidor, IdPk
from app.domain.enums import EstadoRegistro, TipoReferencia
from app.models._tipos import ESTADO_REGISTRO, TIPO_REFERENCIA


class ReferenciaDiagnostico(Base):
    """TRA_REFERENCIAS_DIAGNOSTICO: enlaces sugeridos por la IA (sin verificar)."""

    __tablename__ = "tra_referencias_diagnostico"

    ref_id: Mapped[IdPk]
    dia_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("tra_diagnosticos_ia.dia_id"))
    ref_tipo: Mapped[TipoReferencia] = mapped_column(TIPO_REFERENCIA)
    ref_titulo: Mapped[str] = mapped_column(String(255))
    ref_url: Mapped[str] = mapped_column(Text)
    ref_fuente: Mapped[str | None] = mapped_column(String(100))
    ref_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    ref_fecha_creacion: Mapped[FechaServidor]
