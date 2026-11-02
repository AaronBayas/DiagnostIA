from sqlalchemy import BigInteger, FetchedValue, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, FechaServidor, IdPk
from app.domain.enums import EstadoRegistro, EstadoReparacion
from app.models._tipos import ESTADO_REGISTRO, ESTADO_REPARACION
from app.models.mae_clientes import Cliente
from app.models.mae_dispositivos import Dispositivo
from app.models.mae_usuarios import Usuario


class Ticket(Base):
    """TRA_TICKETS_SERVICIO: orden de servicio, nucleo del modelo."""

    __tablename__ = "tra_tickets_servicio"

    tkt_id: Mapped[IdPk]
    tkt_codigo_seguimiento: Mapped[str] = mapped_column(String(8))
    cli_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("mae_clientes.cli_id"))
    dis_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("mae_dispositivos.dis_id"))
    usr_id_tecnico: Mapped[int] = mapped_column(BigInteger, ForeignKey("mae_usuarios.usr_id"))
    usr_id_registra: Mapped[int] = mapped_column(BigInteger, ForeignKey("mae_usuarios.usr_id"))
    tkt_sintomas_reportados: Mapped[str] = mapped_column(Text)
    tkt_condicion_recepcion: Mapped[str | None] = mapped_column(Text)
    tkt_accesorios_recibidos: Mapped[str | None] = mapped_column(Text)
    # Danio reportado al ingreso (migracion 0004): del catalogo (cda_id) o escrito por el tecnico
    cda_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("mae_catalogo_danios.cda_id"))
    tkt_danio_reportado: Mapped[str | None] = mapped_column(String(255))
    tkt_estado_reparacion: Mapped[EstadoReparacion] = mapped_column(
        ESTADO_REPARACION, server_default=FetchedValue()
    )
    tkt_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    tkt_fecha_creacion: Mapped[FechaServidor]
    tkt_fecha_actualizacion: Mapped[FechaServidor]

    cliente: Mapped[Cliente] = relationship(lazy="joined")
    dispositivo: Mapped[Dispositivo] = relationship(lazy="joined")
    tecnico: Mapped[Usuario] = relationship(lazy="joined", foreign_keys=[usr_id_tecnico])
