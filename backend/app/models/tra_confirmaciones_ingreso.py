from datetime import datetime
from typing import Any

from sqlalchemy import BigInteger, DateTime, FetchedValue, ForeignKey, String
from sqlalchemy.dialects.postgresql import INET, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaOpcional, FechaServidor, IdPk
from app.domain.enums import EstadoConfirmacion, EstadoRegistro
from app.models._tipos import ESTADO_CONFIRMACION, ESTADO_REGISTRO


class ConfirmacionIngreso(Base):
    """TRA_CONFIRMACIONES_INGRESO: aceptacion del ingreso y de los terminos antes de crear el ticket."""

    __tablename__ = "tra_confirmaciones_ingreso"

    cin_id: Mapped[IdPk]
    usr_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("mae_usuarios.usr_id"))
    tyc_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("mae_terminos_condiciones.tyc_id"))
    tkt_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("tra_tickets_servicio.tkt_id"))
    cin_correo_destino: Mapped[str] = mapped_column(String(255))
    cin_datos_formulario: Mapped[dict[str, Any]] = mapped_column(JSONB)
    cin_hash_token: Mapped[str] = mapped_column(String(255))
    cin_estado_confirmacion: Mapped[EstadoConfirmacion] = mapped_column(
        ESTADO_CONFIRMACION, server_default=FetchedValue()
    )
    cin_fecha_envio: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    cin_fecha_expiracion: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    cin_fecha_aceptacion: Mapped[FechaOpcional]
    cin_ip_aceptacion: Mapped[str | None] = mapped_column(INET)
    cin_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    cin_fecha_creacion: Mapped[FechaServidor]
    cin_fecha_actualizacion: Mapped[FechaServidor]
