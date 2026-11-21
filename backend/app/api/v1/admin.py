"""Rutas del administrador: supervision, tickets (solo lectura + reasignar) y tecnicos."""

from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Query, UploadFile

from app.api.deps import AdaptadoresDep, Administrador, Sesion, Tecnicos, Tickets
from app.core.config import MAX_BYTES_FOTO
from app.core.errores import ValidacionError
from app.core.reloj import ZONA_LOCAL, a_local, ahora
from app.domain.enums import EstadoReparacion
from app.domain.rendimiento import Periodo
from app.repositories.tickets import FiltroTickets
from app.schemas.auth import EstadoTecnicoEntrada, TecnicoCreadoSalida, TecnicoEntrada, TecnicoSalida
from app.schemas.comun import Pagina
from app.schemas.paneles import DashboardAdminSalida, RendimientoSalida
from app.schemas.tickets import DetalleCompletoSalida, ReasignacionEntrada, TicketDetalle, TicketFila
from app.services.supervision import SupervisionServicio
from app.services.vistas_detalle import detalle_completo

router = APIRouter(prefix="/admin", tags=["administrador"])


def inicio_dia(dia: date | None) -> datetime | None:
    return datetime.combine(dia, time.min, ZONA_LOCAL) if dia else None


@router.get("/dashboard", response_model=DashboardAdminSalida)
async def dashboard(_: Administrador, sesion: Sesion) -> DashboardAdminSalida:
    return await SupervisionServicio(sesion).dashboard_admin()


@router.get("/rendimiento", response_model=RendimientoSalida)
async def rendimiento(
    _: Administrador,
    sesion: Sesion,
    periodo: Periodo = "semana",
    fecha: date | None = None,
    tecnico_id: int | None = None,
) -> RendimientoSalida:
    hoy = a_local(ahora()).date()
    if fecha is not None and fecha > hoy:
        raise ValidacionError("Elige una fecha de hoy o anterior.", "FECHA_FUTURA", "fecha")
    return await SupervisionServicio(sesion).rendimiento(periodo, fecha or hoy, tecnico_id)


@router.get("/tickets", response_model=Pagina[TicketFila])
async def tickets(
    _: Administrador,
    servicio: Tickets,
    q: str | None = Query(default=None, max_length=100),
    estado: EstadoReparacion | None = None,
    tecnico: int | None = None,
    desde: date | None = None,
    hasta: date | None = None,
    pagina: int = Query(default=1, ge=1),
) -> Pagina[TicketFila]:
    filtro = FiltroTickets(
        texto=q,
        estado=estado,
        tecnico_id=tecnico,
        desde=inicio_dia(desde),
        hasta=inicio_dia(hasta + timedelta(days=1)) if hasta else None,
    )
    return await servicio.listar(filtro, pagina)


@router.get("/tickets/{codigo}", response_model=DetalleCompletoSalida)
async def detalle(
    codigo: str, actor: Administrador, sesion: Sesion, servicio: Tickets
) -> DetalleCompletoSalida:
    return await detalle_completo(sesion, servicio, codigo, actor)


@router.patch("/tickets/{codigo}/tecnico", response_model=TicketDetalle)
async def reasignar(
    codigo: str, entrada: ReasignacionEntrada, actor: Administrador, tecnicos: Tecnicos, servicio: Tickets
) -> TicketDetalle:
    await tecnicos.reasignar(codigo, entrada.tecnico_id)
    return await servicio.detalle(codigo, actor)


@router.get("/tecnicos", response_model=list[TecnicoSalida])
async def listar_tecnicos(_: Administrador, servicio: Tecnicos) -> list[TecnicoSalida]:
    return await servicio.listar()


@router.get("/tecnicos/usuario-sugerido", response_model=dict[str, str])
async def usuario_sugerido(
    _: Administrador,
    servicio: Tecnicos,
    nombres: str = Query(max_length=100),
    primer_apellido: str = Query(max_length=60),
    segundo_apellido: str | None = Query(default=None, max_length=60),
) -> dict[str, str]:
    return {"usuario": await servicio.sugerir_usuario(nombres, primer_apellido, segundo_apellido)}


@router.post("/tecnicos", response_model=TecnicoCreadoSalida, status_code=201)
async def crear_tecnico(
    entrada: TecnicoEntrada, actor: Administrador, servicio: Tecnicos
) -> TecnicoCreadoSalida:
    return await servicio.crear(entrada, actor)


@router.patch("/tecnicos/{usr_id}", response_model=TecnicoSalida)
async def editar_tecnico(
    usr_id: int, entrada: TecnicoEntrada, _: Administrador, servicio: Tecnicos
) -> TecnicoSalida:
    return await servicio.editar(usr_id, entrada)


@router.patch("/tecnicos/{usr_id}/estado", response_model=TecnicoSalida)
async def estado_tecnico(
    usr_id: int, entrada: EstadoTecnicoEntrada, _: Administrador, servicio: Tecnicos
) -> TecnicoSalida:
    return await servicio.cambiar_estado(usr_id, entrada.estado)


@router.post("/tecnicos/{usr_id}/foto", response_model=TecnicoSalida)
async def foto_tecnico(
    usr_id: int, archivo: UploadFile, _: Administrador, servicio: Tecnicos, a: AdaptadoresDep
) -> TecnicoSalida:
    return await servicio.guardar_foto(usr_id, await archivo.read(MAX_BYTES_FOTO + 1), a.almacenamiento)


@router.get("/tecnicos/{usr_id}/tickets", response_model=list[TicketFila])
async def tickets_tecnico(usr_id: int, _: Administrador, servicio: Tecnicos) -> list[TicketFila]:
    return await servicio.tickets_activos(usr_id)


@router.get("/tecnicos-disponibles", response_model=list[dict[str, object]])
async def disponibles_reasignar(
    tipo: int, actor: Administrador, servicio: Tecnicos
) -> list[dict[str, object]]:
    return [d.model_dump() for d in await servicio.disponibles(tipo, actor)]
