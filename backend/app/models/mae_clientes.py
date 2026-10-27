from datetime import datetime

from sqlalchemy import DateTime, FetchedValue, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaServidor, IdPk
from app.domain.enums import EstadoRegistro
from app.models._tipos import ESTADO_REGISTRO


class Cliente(Base):
    """MAE_CLIENTES: clientes del taller, sin credenciales."""

    __tablename__ = "mae_clientes"

    cli_id: Mapped[IdPk]
    cli_nombre_completo: Mapped[str] = mapped_column(String(100))
    cli_telefono: Mapped[str] = mapped_column(String(10))
    cli_correo: Mapped[str] = mapped_column(String(255))
    cli_identificacion: Mapped[str | None] = mapped_column(String(13))
    cli_fecha_consentimiento: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    cli_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    cli_fecha_creacion: Mapped[FechaServidor]
    cli_fecha_actualizacion: Mapped[FechaServidor]
