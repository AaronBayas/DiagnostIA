from sqlalchemy import BigInteger, FetchedValue, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaServidor, IdPk
from app.domain.enums import EstadoRegistro, EstadoReparacion
from app.models._tipos import ESTADO_REGISTRO, ESTADO_REPARACION


class HistorialEstado(Base):
    """HIS_ESTADOS_TICKET: historial de estados (solo insercion)."""

    __tablename__ = "his_estados_ticket"

    het_id: Mapped[IdPk]
    tkt_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("tra_tickets_servicio.tkt_id"))
    het_estado_reparacion: Mapped[EstadoReparacion] = mapped_column(ESTADO_REPARACION)
    usr_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("mae_usuarios.usr_id"))
    het_notas: Mapped[str | None] = mapped_column(Text)
    het_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    het_fecha_cambio: Mapped[FechaServidor]
