from sqlalchemy import BigInteger, FetchedValue, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, FechaServidor, IdPk
from app.domain.enums import EstadoRegistro
from app.models._tipos import ESTADO_REGISTRO
from app.models.mae_marcas import Marca
from app.models.mae_tipos_dispositivo import TipoDispositivo


class Dispositivo(Base):
    """MAE_DISPOSITIVOS: equipos identificados por tipo, marca y serie."""

    __tablename__ = "mae_dispositivos"

    dis_id: Mapped[IdPk]
    tdi_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("mae_tipos_dispositivo.tdi_id"))
    mar_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("mae_marcas.mar_id"))
    dis_modelo: Mapped[str | None] = mapped_column(String(120))
    dis_numero_serie: Mapped[str | None] = mapped_column(String(100))
    dis_color: Mapped[str | None] = mapped_column(String(40))
    dis_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    dis_fecha_creacion: Mapped[FechaServidor]
    dis_fecha_actualizacion: Mapped[FechaServidor]

    tipo: Mapped[TipoDispositivo] = relationship(lazy="joined")
    marca: Mapped[Marca] = relationship(lazy="joined")

    @property
    def descripcion(self) -> str:
        return " ".join(p for p in [self.tipo.tdi_nombre, self.marca.mar_nombre, self.dis_modelo] if p)
