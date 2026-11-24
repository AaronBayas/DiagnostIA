"""DTO de los paneles (administrador y tecnico) y del portal publico."""

from datetime import datetime
from typing import Literal

from pydantic import Field

from app.domain.enums import EstadoConfirmacion, EstadoOrdenTrabajo, EstadoReparacion
from app.schemas.comun import Cantidad, Dinero, Dto
from app.schemas.tickets import EtapaSalida, TicketFila

# ---------- Administrador ----------


class Indicadores(Dto):
    activos: int
    variacion_semanal: int
    finalizados_mes: int
    variacion_mes_anterior: int
    cancelados_mes: int
    porcentaje_cancelados: float


class ConteoEstado(Dto):
    estado: EstadoReparacion
    total: int


class CargaTecnico(Dto):
    id: int
    nombre: str
    foto_url: str | None
    especialidades: list[str]
    tickets_activos: int


class TiempoEstado(Dto):
    estado: EstadoReparacion
    segundos: float | None


class OpcionTecnico(Dto):
    id: int
    nombre: str


class RendimientoTecnico(Dto):
    id: int
    nombre: str
    foto_url: str | None
    asignados: int
    finalizados: int
    activos: int
    atrasados: int
    cancelados: int
    porcentaje_a_tiempo: float | None
    promedio_segundos: float | None


class RendimientoSalida(Dto):
    periodo: Literal["dia", "semana", "mes"]
    desde: datetime
    hasta: datetime
    tecnicos_disponibles: list[OpcionTecnico]
    total: RendimientoTecnico
    variacion_asignados: int
    filas: list[RendimientoTecnico]


class DashboardAdminSalida(Dto):
    indicadores: Indicadores
    por_estado: list[ConteoEstado]
    carga: list[CargaTecnico]
    tiempos: list[TiempoEstado]
    ultimos: list[TicketFila]


# ---------- Tecnico ----------


class ConfirmacionPendiente(Dto):
    id: int
    correo: str
    cliente: str
    estado: EstadoConfirmacion
    fecha_expiracion: datetime


class DashboardTecnicoSalida(Dto):
    contadores: list[ConteoEstado]
    activos: list[TicketFila]
    confirmaciones: list[ConfirmacionPendiente]


# ---------- Portal publico ----------


class ConfiguracionPublica(Dto):
    negocio: str
    telefono: str
    whatsapp: str
    correo: str | None
    direccion: str | None
    horario: str
    costo_revision: Dinero


class TerminosSalida(Dto):
    version: str
    fecha_vigencia: datetime
    contenido: str


class ConsultaEntrada(Dto):
    codigo: str = Field(min_length=4, max_length=8, pattern=r"^[A-Za-z0-9]+$")
    ultimos4: str = Field(pattern=r"^\d{4}$")


class ConsultaSalida(Dto):
    codigo: str


class LineaPublica(Dto):
    descripcion: str
    cantidad: Cantidad
    precio_unitario: Dinero
    importe: Dinero
    cambio: Literal["NUEVA", "MODIFICADA", "ELIMINADA"] | None = None
    antes: str | None = None


class OrdenPublica(Dto):
    version: int
    numero: str
    estado: EstadoOrdenTrabajo
    fecha_envio: datetime | None
    fecha_respuesta: datetime | None
    total: Dinero
    costo_revision: Dinero
    lineas: list[LineaPublica]
    danio_reportado: str | None = None
    danio_encontrado: str | None = None


class OrdenPendientePublica(OrdenPublica):
    anterior: OrdenPublica | None


class OrdenHistorialPublica(Dto):
    version: int
    fecha: datetime | None
    total: Dinero
    estado: EstadoOrdenTrabajo


class EquipoPublico(Dto):
    tipo: str
    marca: str
    modelo: str | None
    color: str | None
    serial: str | None
    fecha_ingreso: datetime


class CancelacionPublica(Dto):
    version: int
    fecha: datetime
    costo_revision: Dinero


class SeguimientoSalida(Dto):
    codigo: str
    nombre_cliente: str
    estado: EstadoReparacion
    equipo: EquipoPublico
    etapas: list[EtapaSalida]
    orden_pendiente: OrdenPendientePublica | None
    historial_ordenes: list[OrdenHistorialPublica]
    version_aceptada: int | None
    cancelacion: CancelacionPublica | None
    consultado: datetime
    # Danio de la ultima orden enviada; sin orden, el reportado al ingreso (migracion 0004)
    danio_reportado: str | None = None
    danio_encontrado: str | None = None


class RespuestaOrdenEntrada(Dto):
    decision: Literal["ACEPTADA", "RECHAZADA"]


class ConfirmacionPublicaSalida(Dto):
    estado: Literal["PENDIENTE", "ACEPTADA", "EXPIRADA", "ANULADA"]
    cliente: str | None
    telefono: str | None
    correo: str | None
    equipo: dict[str, str | None] | None
    sintomas: str | None
    condicion: str | None
    accesorios: str | None
    danio: str | None = None
    tecnico: str | None
    fecha: datetime | None
    fecha_expiracion: datetime | None
    terminos: TerminosSalida | None
    taller: ConfiguracionPublica


class AceptarIngresoEntrada(Dto):
    acepta_terminos: Literal[True]
