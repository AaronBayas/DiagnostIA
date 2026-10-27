from sqlalchemy import Boolean, FetchedValue, String
from sqlalchemy.dialects.postgresql import INET
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaServidor, IdPk
from app.domain.enums import EstadoRegistro
from app.models._tipos import ESTADO_REGISTRO


class IntentoAcceso(Base):
    """HIS_INTENTOS_ACCESO: intentos de consulta al portal publico."""

    __tablename__ = "his_intentos_acceso"

    hia_id: Mapped[IdPk]
    hia_codigo_ingresado: Mapped[str] = mapped_column(String(20))
    hia_direccion_ip: Mapped[str] = mapped_column(INET)
    hia_exitoso: Mapped[bool] = mapped_column(Boolean)
    hia_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    hia_fecha_intento: Mapped[FechaServidor]
