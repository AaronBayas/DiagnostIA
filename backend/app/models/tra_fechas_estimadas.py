from datetime import datetime

from sqlalchemy import BigInteger, DateTime, FetchedValue, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaServidor, IdPk
from app.domain.enums import EstadoRegistro, EstadoReparacion
from app.models._tipos import ESTADO_REGISTRO, ESTADO_REPARACION


class FechaEstimada(Base):
    """TRA_FECHAS_ESTIMADAS: fecha estimada de cada etapa, visible para el cliente."""

    __tablename__ = "tra_fechas_estimadas"

    fes_id: Mapped[IdPk]
    tkt_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("tra_tickets_servicio.tkt_id"))
    fes_estado_reparacion: Mapped[EstadoReparacion] = mapped_column(ESTADO_REPARACION)
    fes_fecha_estimada: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    usr_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("mae_usuarios.usr_id"))
    fes_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    fes_fecha_creacion: Mapped[FechaServidor]
    fes_fecha_actualizacion: Mapped[FechaServidor]
