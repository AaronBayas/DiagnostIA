"""DTO de ingreso, tickets, diagnostico, ordenes de trabajo, notificaciones e historial."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import EmailStr, Field, field_validator

from app.domain.enums import (
    CanalNotificacion,
    EstadoConfirmacion,
    EstadoEnvio,
    EstadoOrdenTrabajo,
    EstadoReparacion,
    EstadoSolicitudIA,
    EstadoValidacion,
    TipoAnalisisIA,
    TipoItemOrden,
    TipoNotificacionCliente,
    TipoNotificacionUsuario,
)
from app.schemas.comun import (
    Cantidad,
    ColorOpcional,
    Descripcion,
    DescripcionConLineas,
    DescripcionCorta,
    DescripcionOpcional,
    Dinero,
    Dto,
    EventoSalida,
    MarcaOpcional,
    ModeloOpcional,
    NombrePersona,
    SerieOpcional,
    UsuarioResumen,
    identificacion_valida,
)

# ---------- Ingreso ----------


class ClienteIngreso(Dto):
    nombre_completo: NombrePersona = Field(min_length=3, max_length=100)
    telefono: str = Field(pattern=r"^09\d{8}$")
    correo: EmailStr
    identificacion: str | None = Field(default=None, pattern=r"^\d{10}(\d{3})?$")

    @field_validator("identificacion", mode="before")
    @classmethod
    def _vacio(cls, valor: object) -> object:
        return None if valor == "" else valor

    @field_validator("identificacion")
    @classmethod
    def _identificacion(cls, valor: str | None) -> str | None:
        if valor is not None and not identificacion_valida(valor):
            documento = "La cédula no es válida" if len(valor) == 10 else "El RUC no es válido"
            raise ValueError(f"{documento}: revisa los dígitos.")
        return valor


class EquipoIngreso(Dto):
    tipo_id: int
    marca_id: int | None = None
    marca_nueva: MarcaOpcional = Field(default=None, max_length=80)
    modelo: ModeloOpcional = Field(default=None, max_length=120)
    color: ColorOpcional = Field(default=None, max_length=40)
    numero_serie: SerieOpcional = Field(default=None, max_length=100)


class RecepcionIngreso(Dto):
    sintomas: Descripcion = Field(min_length=10, max_length=4000)
    condicion: DescripcionOpcional = Field(default=None, max_length=2000)
    accesorios: DescripcionOpcional = Field(default=None, max_length=1000)
    tecnico_id: int
    # Danio reportado: del catalogo del tipo de equipo o escrito si no esta en la lista. Son opcionales aqui
    # porque las confirmaciones guardadas antes del catalogo no los traen; el servicio exige uno al crear.
    danio_id: int | None = None
    danio_otro: DescripcionOpcional = Field(default=None, max_length=255)


class FotoIngreso(Dto):
    posicion: int = Field(ge=1, le=3)
    clave: str = Field(pattern=r"^temporales/[0-9a-f]{32}\.(jpg|png|webp)$")


class FormularioIngreso(Dto):
    cliente: ClienteIngreso
    equipo: EquipoIngreso
    recepcion: RecepcionIngreso
    fotos: list[FotoIngreso] = Field(min_length=1, max_length=3)

    @field_validator("fotos")
    @classmethod
    def _posiciones_unicas(cls, fotos: list[FotoIngreso]) -> list[FotoIngreso]:
        if len({f.posicion for f in fotos}) != len(fotos):
            raise ValueError("Cada zona admite una sola foto.")
        return sorted(fotos, key=lambda f: f.posicion)


class ArchivoTemporalSalida(Dto):
    clave: str
    tipo_mime: str
    tamano_bytes: int


class ConfirmacionSalida(Dto):
    id: int
    estado: EstadoConfirmacion
    correo: str
    fecha_envio: datetime
    fecha_expiracion: datetime
    fecha_aceptacion: datetime | None
    envio_estado: EstadoEnvio | None
    envio_error: str | None
    formulario: FormularioIngreso
    codigo_ticket: str | None


class TicketCreadoSalida(Dto):
    codigo: str


class IngresoPresencialEntrada(Dto):
    """v1.8: el tecnico registra que el cliente acepto los terminos en el local."""

    formulario: FormularioIngreso
    acepta_terminos: bool


class IngresoPresencialSalida(Dto):
    codigo: str
    correo: str
    envio_estado: EstadoEnvio | None


class ClienteEncontrado(Dto):
    id: int
    nombre_completo: str
    telefono: str
    correo: str
    identificacion: str | None


# ---------- Tickets ----------


class TicketFila(Dto):
    codigo: str
    estado: EstadoReparacion
    cliente: str
    equipo: str
    tipo: str
    serial: str | None
    tecnico: UsuarioResumen
    fecha_ingreso: datetime


class EtapaSalida(Dto):
    estado: EstadoReparacion
    fecha_real: datetime | None
    fecha_estimada: datetime | None


class ClienteDetalle(Dto):
    id: int
    nombre_completo: str
    telefono: str
    correo: str
    identificacion: str | None


class EquipoDetalle(Dto):
    tipo: str
    marca: str
    modelo: str | None
    color: str | None
    serial: str | None


class FotoSalida(Dto):
    posicion: int
    zona: str | None
    url: str


class ConfirmacionDetalle(Dto):
    fecha_aceptacion: datetime | None
    terminos_version: str | None
    ip_parcial: str | None


class CancelacionSalida(Dto):
    version: int
    fecha: datetime
    costo_revision: Dinero


class Permiso(Dto):
    permitido: bool
    motivo: str | None = None


class PermisosTicket(Dto):
    avanzar: Permiso
    siguiente_estado: EstadoReparacion | None
    solicitar_ia: Permiso
    editar_diagnostico: Permiso
    crear_orden: Permiso
    editar_fechas: Permiso
    reasignar: Permiso


class TicketDetalle(Dto):
    codigo: str
    estado: EstadoReparacion
    fecha_ingreso: datetime
    cliente: ClienteDetalle
    equipo: EquipoDetalle
    sintomas: str
    condicion: str | None
    accesorios: str | None
    danio_reportado: str | None
    tecnico: UsuarioResumen
    tipo_id: int
    etapas: list[EtapaSalida]
    fotos: list[FotoSalida]
    confirmacion: ConfirmacionDetalle | None
    cancelacion: CancelacionSalida | None
    tiene_diagnostico_final: bool
    estado_ultima_orden: EstadoOrdenTrabajo | None
    permisos: PermisosTicket


class AvanceEntrada(Dto):
    nota: DescripcionOpcional = Field(default=None, max_length=1000)


class FechasEstimadasEntrada(Dto):
    DIAGNOSTICO: datetime
    EN_REPARACION: datetime
    PRUEBAS: datetime
    LISTO: datetime


class ReasignacionEntrada(Dto):
    tecnico_id: int


# ---------- Diagnostico ----------


class SolicitudIAEntrada(Dto):
    tipo: TipoAnalisisIA
    imagenes: list[int] = Field(default_factory=list, max_length=3)


class ReferenciaSalida(Dto):
    tipo: str
    titulo: str
    url: str
    fuente: str | None


class ObservacionImagenSalida(Dto):
    foto: str
    observacion: str
    relacion: Literal["CONFIRMA", "CONTRADICE", "NO_CONCLUYENTE"]


class CausaProbableSalida(Dto):
    causa: str
    probabilidad: Literal["ALTA", "MEDIA", "BAJA"]
    evidencia: str


class PasoReparacionSalida(Dto):
    fase: Literal["COMPROBACION", "REPARACION", "PRUEBA_FINAL"]
    titulo: str
    detalle: str
    herramientas: list[str]
    precaucion: str
    verificacion: str


class DetalleIASalida(Dto):
    """Analisis completo de la v1.3; los analisis anteriores no lo tienen (detalle = null)."""

    diagnostico_general: str
    coincidencia_con_reporte: Literal["CONFIRMA", "PARCIAL", "CONTRADICE", "NO_CONCLUYENTE"]
    observaciones_imagenes: list[ObservacionImagenSalida]
    causas_probables: list[CausaProbableSalida]
    dificultad: Literal["BAJA", "MEDIA", "ALTA"]
    herramientas: list[str]
    repuestos_posibles: list[str]
    advertencias: list[str]
    pasos: list[PasoReparacionSalida]
    limitaciones: str


class DiagnosticoIASalida(Dto):
    id: int
    tipo: TipoAnalisisIA
    estado: EstadoSolicitudIA
    modelo: str
    danio: str | None
    procedimiento: str | None
    detalle: DetalleIASalida | None = None
    confianza: float | None
    nivel_confianza: Literal["ALTA", "MEDIA", "BAJA"] | None
    referencias: list[ReferenciaSalida]
    mensaje_error: str | None
    imagenes: list[int]
    validacion: EstadoValidacion
    validado_por: str | None
    fecha_validacion: datetime | None
    solicitado_por: str
    fecha: datetime
    latencia_ms: int | None


class ValidacionEntrada(Dto):
    decision: Literal["APROBADO", "AJUSTADO", "RECHAZADO"]


class DiagnosticoFinalEntrada(Dto):
    danio: Descripcion = Field(min_length=3, max_length=4000)
    procedimiento: DescripcionConLineas = Field(
        min_length=3, max_length=12000
    )  # los pasos de la IA son detallados
    notas: DescripcionOpcional = Field(default=None, max_length=4000)
    diagnostico_ia_id: int | None = None


class BaseIASalida(Dto):
    id: int
    tipo: TipoAnalisisIA
    fecha: datetime


class DiagnosticoFinalSalida(Dto):
    danio: str
    procedimiento: str
    notas: str | None
    basado_en: BaseIASalida | None
    autor: str
    fecha_actualizacion: datetime


# ---------- Orden de trabajo ----------


class LineaEntrada(Dto):
    tipo: TipoItemOrden
    descripcion: DescripcionCorta = Field(min_length=1, max_length=255)
    cantidad: Decimal = Field(gt=0, max_digits=10, decimal_places=2)
    precio_unitario: Decimal = Field(ge=0, max_digits=12, decimal_places=2)


class LineasEntrada(Dto):
    lineas: list[LineaEntrada] = Field(max_length=100)


class LineaSalida(Dto):
    id: int
    tipo: TipoItemOrden
    descripcion: str
    cantidad: Cantidad
    precio_unitario: Dinero
    total: Dinero


class OrdenSalida(Dto):
    id: int
    numero: str
    version: int
    estado: EstadoOrdenTrabajo
    cliente: str
    identificacion: str | None
    fecha_creacion: datetime
    fecha_envio: datetime | None
    fecha_respuesta: datetime | None
    costo_revision: Dinero
    total: Dinero
    lineas: list[LineaSalida]
    danio_reportado: str | None
    danio_encontrado: str | None


class DanioOrdenEntrada(Dto):
    """Vacio si se confirmo el danio reportado al ingreso; con texto si se encontro otro danio."""

    danio_encontrado: DescripcionOpcional = Field(default=None, max_length=2000)


class NuevaVersionEntrada(Dto):
    copiar_vigente: bool = True


class EnvioOrdenSalida(Dto):
    orden: OrdenSalida
    avisos: list["NotificacionClienteSalida"]


# ---------- Notificaciones ----------


class NotificacionClienteSalida(Dto):
    id: int
    canal: CanalNotificacion
    tipo: TipoNotificacionCliente
    destinatario: str
    estado: EstadoEnvio
    intentos: int
    mensaje_error: str | None
    fecha: datetime
    fecha_envio: datetime | None


class NotificacionUsuarioSalida(Dto):
    id: int
    tipo: TipoNotificacionUsuario
    mensaje: str
    codigo: str
    leida: bool
    fecha: datetime


class BandejaSalida(Dto):
    elementos: list[NotificacionUsuarioSalida]
    sin_leer: int


# ---------- Historial ----------


class HistorialSalida(Dto):
    eventos: list[EventoSalida]
    ingresos_equipo: list[TicketFila]
    otros_equipos: list[TicketFila]


class DetalleCompletoSalida(Dto):
    resumen: TicketDetalle
    diagnosticos_ia: list[DiagnosticoIASalida]
    diagnostico_final: DiagnosticoFinalSalida | None
    ordenes: list[OrdenSalida]
    notificaciones: list[NotificacionClienteSalida]
    historial: HistorialSalida


class DispositivoEncontrado(Dto):
    existe: bool
    equipo: EquipoDetalle | None
    ingresos: list[TicketFila]
