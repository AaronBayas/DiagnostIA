from sqlalchemy import BigInteger, FetchedValue, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaServidor, IdPk
from app.domain.enums import EstadoRegistro
from app.models._tipos import ESTADO_REGISTRO


class DiagnosticoFinal(Base):
    """TRA_DIAGNOSTICOS_FINALES: diagnostico definitivo del tecnico (1:1 con el ticket)."""

    __tablename__ = "tra_diagnosticos_finales"

    dfi_id: Mapped[IdPk]
    tkt_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("tra_tickets_servicio.tkt_id"))
    dia_id: Mapped[int | None] = mapped_column(BigInteger)
    usr_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("mae_usuarios.usr_id"))
    dfi_danio_final: Mapped[str] = mapped_column(Text)
    dfi_procedimiento_final: Mapped[str] = mapped_column(Text)
    dfi_notas: Mapped[str | None] = mapped_column(Text)
    dfi_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    dfi_fecha_creacion: Mapped[FechaServidor]
    dfi_fecha_actualizacion: Mapped[FechaServidor]
