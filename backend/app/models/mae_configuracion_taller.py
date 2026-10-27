from decimal import Decimal

from sqlalchemy import FetchedValue, Numeric, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaServidor
from app.domain.enums import EstadoRegistro
from app.models._tipos import ESTADO_REGISTRO


class ConfiguracionTaller(Base):
    """MAE_CONFIGURACION_TALLER: parametros del taller (fila unica)."""

    __tablename__ = "mae_configuracion_taller"

    cfg_id: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    cfg_nombre_negocio: Mapped[str] = mapped_column(String(150))
    cfg_telefono_contacto: Mapped[str] = mapped_column(String(20))
    cfg_telefono_whatsapp: Mapped[str] = mapped_column(String(20))
    cfg_correo_contacto: Mapped[str | None] = mapped_column(String(255))
    cfg_direccion: Mapped[str | None] = mapped_column(String(255))
    cfg_costo_revision: Mapped[Decimal] = mapped_column(Numeric(12, 2), server_default=FetchedValue())
    cfg_horas_expiracion_cin: Mapped[int] = mapped_column(SmallInteger, server_default=FetchedValue())
    cfg_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    cfg_fecha_creacion: Mapped[FechaServidor]
    cfg_fecha_actualizacion: Mapped[FechaServidor]
