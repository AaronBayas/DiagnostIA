from decimal import Decimal
from typing import Any

from sqlalchemy import BigInteger, FetchedValue, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, FechaOpcional, FechaServidor, IdPk
from app.domain.enums import EstadoRegistro, EstadoSolicitudIA, EstadoValidacion, TipoAnalisisIA
from app.models._tipos import ESTADO_REGISTRO, ESTADO_SOLICITUD_IA, ESTADO_VALIDACION, TIPO_ANALISIS_IA


class DiagnosticoIA(Base):
    """TRA_DIAGNOSTICOS_IA: una fila por cada solicitud al modelo."""

    __tablename__ = "tra_diagnosticos_ia"

    dia_id: Mapped[IdPk]
    tkt_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("tra_tickets_servicio.tkt_id"))
    usr_id_solicita: Mapped[int] = mapped_column(BigInteger, ForeignKey("mae_usuarios.usr_id"))
    dia_tipo_analisis: Mapped[TipoAnalisisIA] = mapped_column(TIPO_ANALISIS_IA)
    dia_modelo: Mapped[str] = mapped_column(String(60))
    dia_sintomas_enviados: Mapped[str] = mapped_column(Text)
    dia_condicion_enviada: Mapped[str | None] = mapped_column(Text)
    dia_accesorios_enviados: Mapped[str | None] = mapped_column(Text)
    dia_estado_solicitud: Mapped[EstadoSolicitudIA] = mapped_column(
        ESTADO_SOLICITUD_IA, server_default=FetchedValue()
    )
    dia_danio_sugerido: Mapped[str | None] = mapped_column(Text)
    dia_procedimiento_sugerido: Mapped[str | None] = mapped_column(Text)
    dia_confianza: Mapped[Decimal | None] = mapped_column(Numeric(4, 3))
    dia_respuesta_json: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    dia_mensaje_error: Mapped[str | None] = mapped_column(Text)
    dia_latencia_ms: Mapped[int | None] = mapped_column(Integer)
    dia_tokens_totales: Mapped[int | None] = mapped_column(Integer)
    dia_estado_validacion: Mapped[EstadoValidacion] = mapped_column(
        ESTADO_VALIDACION, server_default=FetchedValue()
    )
    usr_id_valida: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("mae_usuarios.usr_id"))
    dia_fecha_validacion: Mapped[FechaOpcional]
    dia_estado: Mapped[EstadoRegistro] = mapped_column(ESTADO_REGISTRO, server_default=FetchedValue())
    dia_fecha_creacion: Mapped[FechaServidor]
    dia_fecha_actualizacion: Mapped[FechaServidor]
