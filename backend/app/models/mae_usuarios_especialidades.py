from sqlalchemy import BigInteger, FetchedValue, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaServidor
from app.domain.enums import EstadoRegistro
from app.models._tipos import ESTADO_REGISTRO


class UsuarioEspecialidad(Base):
    """MAE_USUARIOS_ESPECIALIDADES: especialidades de cada tecnico."""

    __tablename__ = "mae_usuarios_especialidades"

    usr_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("mae_usuarios.usr_id"), primary_key=True)
    tdi_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("mae_tipos_dispositivo.tdi_id"), primary_key=True
    )
    ues_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    ues_fecha_creacion: Mapped[FechaServidor]
