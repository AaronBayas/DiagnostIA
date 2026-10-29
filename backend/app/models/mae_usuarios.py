from datetime import datetime

from sqlalchemy import BigInteger, Boolean, FetchedValue, ForeignKey, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaOpcional, FechaServidor, IdPk
from app.domain.enums import EstadoRegistro, RolUsuario
from app.models._tipos import ESTADO_REGISTRO, ROL_USUARIO


class Usuario(Base):
    """MAE_USUARIOS: personal con acceso (administradores y tecnicos)."""

    __tablename__ = "mae_usuarios"

    usr_id: Mapped[IdPk]
    usr_nombre_usuario: Mapped[str] = mapped_column(String(50))
    usr_nombres: Mapped[str] = mapped_column(String(100))
    usr_primer_apellido: Mapped[str] = mapped_column(String(60))
    usr_segundo_apellido: Mapped[str | None] = mapped_column(String(60))
    usr_correo: Mapped[str] = mapped_column(String(255))
    usr_hash_contrasena: Mapped[str] = mapped_column(String(255))
    usr_rol: Mapped[RolUsuario] = mapped_column(ROL_USUARIO)
    usr_foto_clave: Mapped[str | None] = mapped_column(String(500))
    usr_debe_cambiar_contrasena: Mapped[bool] = mapped_column(Boolean, server_default=FetchedValue())
    usr_fecha_cambio_contrasena: Mapped[FechaOpcional]
    usr_intentos_fallidos: Mapped[int] = mapped_column(SmallInteger, server_default=FetchedValue())
    usr_bloqueado_hasta: Mapped[FechaOpcional]
    usr_ultimo_acceso: Mapped[FechaOpcional]
    usr_ultima_ip: Mapped[str | None] = mapped_column(String(45))
    usr_ultimo_navegador: Mapped[str | None] = mapped_column(String(120))
    usr_fecha_solicitud_recuperacion: Mapped[FechaOpcional]
    usr_id_creador: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("mae_usuarios.usr_id"))
    usr_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    usr_fecha_creacion: Mapped[FechaServidor]
    usr_fecha_actualizacion: Mapped[FechaServidor]

    @property
    def nombre_completo(self) -> str:
        partes = [self.usr_nombres, self.usr_primer_apellido, self.usr_segundo_apellido]
        return " ".join(p for p in partes if p)

    @property
    def nombre_corto(self) -> str:
        return f"{self.usr_nombres.split()[0]} {self.usr_primer_apellido}"

    def bloqueado(self, momento: datetime) -> bool:
        return self.usr_bloqueado_hasta is not None and self.usr_bloqueado_hasta > momento
