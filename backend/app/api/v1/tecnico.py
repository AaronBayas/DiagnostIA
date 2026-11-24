"""Rutas del tecnico: panel, ingreso, detalle con pestanas, diagnostico, orden de trabajo y avisos."""

from typing import Literal

import anyio
from fastapi import APIRouter, BackgroundTasks, Query, Request, UploadFile, status
from fastapi.responses import Response

from app.api.deps import (
    AdaptadoresDep,
    Avisos,
    Diagnosticos,
    Ingreso,
    Ordenes,
    Personal,
    Sesion,
    Tecnico,
    Tecnicos,
    Tickets,
)
from app.core.config import MAX_BYTES_FOTO
from app.core.errores import NoEncontradoError
from app.db.sesion import fabrica_sesiones
from app.domain.enums import EstadoReparacion
from app.repositories.notificaciones import NotificacionesClienteRepositorio
from app.repositories.tickets import FiltroTickets, ImagenesRepositorio
from app.schemas.auth import TecnicoDisponibleSalida
from app.schemas.comun import Pagina
from app.schemas.paneles import DashboardTecnicoSalida
from app.schemas.tickets import (
    ArchivoTemporalSalida,
    AvanceEntrada,
    ClienteEncontrado,
    ConfirmacionSalida,
    DanioOrdenEntrada,
    DiagnosticoFinalEntrada,
    DiagnosticoFinalSalida,
    DiagnosticoIASalida,
    DispositivoEncontrado,
    EnvioOrdenSalida,
    EtapaSalida,
    FechasEstimadasEntrada,
    FormularioIngreso,
    HistorialSalida,
    IngresoPresencialEntrada,
    IngresoPresencialSalida,
    LineasEntrada,
    NotificacionClienteSalida,
    NuevaVersionEntrada,
    OrdenSalida,
    SolicitudIAEntrada,
    TicketCreadoSalida,
    TicketDetalle,
    TicketFila,
    ValidacionEntrada,
)
from app.services.diagnosticos import ejecutar_analisis
from app.services.mapeo import notificacion_cliente_salida
from app.services.supervision import SupervisionServicio
from app.services.vistas_detalle import HistorialServicio

router = APIRouter(prefix="/tecnico", tags=["tecnico"])
TAMANO_LISTA_TECNICO = 200


@router.get("/dashboard", response_model=DashboardTecnicoSalida)
async def dashboard(actor: Tecnico, sesion: Sesion) -> DashboardTecnicoSalida:
    return await SupervisionServicio(sesion).dashboard_tecnico(actor)


@router.get("/buscar", response_model=list[TicketFila])
async def buscar(actor: Tecnico, servicio: Tickets, q: str = Query(max_length=100)) -> list[TicketFila]:
    return await servicio.buscar_rapido(q, actor)


@router.get("/tickets", response_model=Pagina[TicketFila])
async def mis_tickets(
    actor: Tecnico,
    servicio: Tickets,
    q: str | None = Query(default=None, max_length=100),
    estado: EstadoReparacion | None = None,
    orden: Literal["recientes", "antiguos"] = "recientes",
) -> Pagina[TicketFila]:
    filtro = FiltroTickets(texto=q, estado=estado, tecnico_id=actor.id, mas_antiguos=orden == "antiguos")
    return await servicio.listar(filtro, 1, TAMANO_LISTA_TECNICO)


@router.get("/tickets/{codigo}", response_model=TicketDetalle)
async def detalle(codigo: str, actor: Tecnico, servicio: Tickets) -> TicketDetalle:
    return await servicio.detalle(codigo, actor)


# ----- Apoyo al ingreso -----


@router.get("/clientes/buscar", response_model=ClienteEncontrado | None)
async def buscar_cliente(
    _: Tecnico,
    servicio: Ingreso,
    identificacion: str | None = Query(default=None, pattern=r"^\d{10}(\d{3})?$"),
    telefono: str | None = Query(default=None, pattern=r"^09\d{8}$"),
) -> ClienteEncontrado | None:
    return await servicio.buscar_cliente(identificacion, telefono)


@router.get("/dispositivos/buscar", response_model=DispositivoEncontrado)
async def buscar_dispositivo(
    _: Tecnico, servicio: Ingreso, serial: str = Query(min_length=1, max_length=100)
) -> DispositivoEncontrado:
    return await servicio.buscar_dispositivo(serial)


@router.get("/tecnicos-disponibles", response_model=list[TecnicoDisponibleSalida])
async def tecnicos_disponibles(
    tipo: int, actor: Tecnico, servicio: Tecnicos
) -> list[TecnicoDisponibleSalida]:
    return await servicio.disponibles(tipo, actor)


@router.post("/archivos/temporales", response_model=ArchivoTemporalSalida, status_code=201)
async def subir_temporal(archivo: UploadFile, _: Tecnico, servicio: Ingreso) -> ArchivoTemporalSalida:
    return await servicio.subir_temporal(await archivo.read(MAX_BYTES_FOTO + 1))


# ----- Confirmacion de ingreso -----


@router.post("/confirmaciones", response_model=ConfirmacionSalida, status_code=201)
async def crear_confirmacion(
    formulario: FormularioIngreso, actor: Tecnico, servicio: Ingreso
) -> ConfirmacionSalida:
    return await servicio.crear_confirmacion(formulario, actor)


@router.get("/confirmaciones/{cin_id}", response_model=ConfirmacionSalida)
async def estado_confirmacion(cin_id: int, actor: Tecnico, servicio: Ingreso) -> ConfirmacionSalida:
    return await servicio.obtener(cin_id, actor)


@router.post("/confirmaciones/{cin_id}/reenviar", response_model=ConfirmacionSalida)
async def reenviar_confirmacion(cin_id: int, actor: Tecnico, servicio: Ingreso) -> ConfirmacionSalida:
    return await servicio.reenviar(cin_id, actor)


@router.post("/confirmaciones/{cin_id}/anular", response_model=ConfirmacionSalida)
async def anular_confirmacion(cin_id: int, actor: Tecnico, servicio: Ingreso) -> ConfirmacionSalida:
    return await servicio.anular(cin_id, actor)


@router.post("/ingresos", response_model=IngresoPresencialSalida, status_code=201)
async def registrar_ingreso(
    entrada: IngresoPresencialEntrada, actor: Tecnico, servicio: Ingreso
) -> IngresoPresencialSalida:
    """v1.8: el cliente acepta los terminos en el local; se guarda el ticket y se envia la copia."""
    return await servicio.registrar_presencial(entrada, actor)


@router.post("/confirmaciones/{cin_id}/ticket", response_model=TicketCreadoSalida, status_code=201)
async def guardar_ingreso(cin_id: int, actor: Tecnico, servicio: Ingreso) -> TicketCreadoSalida:
    ticket = await servicio.guardar_ticket(cin_id, actor)
    return TicketCreadoSalida(codigo=ticket.tkt_codigo_seguimiento)


# ----- Operacion del ticket -----


@router.post("/tickets/{codigo}/estado", response_model=TicketDetalle)
async def avanzar_estado(
    codigo: str, entrada: AvanceEntrada, actor: Tecnico, servicio: Tickets
) -> TicketDetalle:
    await servicio.avanzar_estado(codigo, entrada.nota, actor)
    return await servicio.detalle(codigo, actor)


@router.put("/tickets/{codigo}/fechas-estimadas", response_model=list[EtapaSalida])
async def fechas_estimadas(
    codigo: str, entrada: FechasEstimadasEntrada, actor: Tecnico, servicio: Tickets
) -> list[EtapaSalida]:
    return await servicio.guardar_fechas(codigo, entrada, actor)


@router.get("/tickets/{codigo}/fotos/{posicion}")
async def foto(
    codigo: str, posicion: int, actor: Personal, servicio: Tickets, sesion: Sesion, a: AdaptadoresDep
) -> Response:
    ticket = await servicio.obtener(codigo, actor)
    imagen = next(
        (
            i
            for i in await ImagenesRepositorio(sesion).del_ticket(ticket.tkt_id)
            if i.img_posicion == posicion
        ),
        None,
    )
    if imagen is None:
        raise NoEncontradoError("No hay foto en esa posición.")
    try:
        contenido = await a.almacenamiento.leer(imagen.img_clave_almacenamiento)
    except FileNotFoundError as error:  # la base es compartida; el archivo puede estar en otro equipo
        raise NoEncontradoError("La foto no está disponible en este equipo.") from error
    return Response(
        contenido, media_type=imagen.img_tipo_mime, headers={"Cache-Control": "private, max-age=3600"}
    )


@router.get("/tickets/{codigo}/historial", response_model=HistorialSalida)
async def historial(codigo: str, actor: Personal, servicio: Tickets, sesion: Sesion) -> HistorialSalida:
    ticket = await servicio.obtener(codigo, actor)
    return await HistorialServicio(sesion).historial(ticket)


# ----- Diagnostico -----


@router.post(
    "/tickets/{codigo}/diagnosticos-ia",
    response_model=DiagnosticoIASalida,
    status_code=status.HTTP_202_ACCEPTED,
)
async def solicitar_analisis(
    codigo: str,
    entrada: SolicitudIAEntrada,
    actor: Tecnico,
    servicio: Diagnosticos,
    sesion: Sesion,
    a: AdaptadoresDep,
    tareas: BackgroundTasks,
) -> DiagnosticoIASalida:
    diagnostico = await servicio.solicitar(codigo, entrada, actor)
    salida = (await servicio.salidas([diagnostico]))[0]
    await sesion.commit()  # la tarea en segundo plano debe ver la fila ya confirmada
    tareas.add_task(ejecutar_analisis, diagnostico.dia_id, fabrica_sesiones(), a)
    return salida


@router.get("/tickets/{codigo}/diagnosticos-ia", response_model=list[DiagnosticoIASalida])
async def analisis(codigo: str, actor: Tecnico, servicio: Diagnosticos) -> list[DiagnosticoIASalida]:
    return await servicio.listar(codigo, actor)


@router.post("/diagnosticos-ia/{dia_id}/validacion", response_model=DiagnosticoIASalida)
async def validar(
    dia_id: int, entrada: ValidacionEntrada, actor: Tecnico, servicio: Diagnosticos
) -> DiagnosticoIASalida:
    return await servicio.validar(dia_id, entrada.decision, actor)


@router.get("/tickets/{codigo}/diagnostico-final", response_model=DiagnosticoFinalSalida | None)
async def ver_final(codigo: str, actor: Tecnico, servicio: Diagnosticos) -> DiagnosticoFinalSalida | None:
    return await servicio.obtener_final(codigo, actor)


@router.put("/tickets/{codigo}/diagnostico-final", response_model=DiagnosticoFinalSalida)
async def guardar_final(
    codigo: str, entrada: DiagnosticoFinalEntrada, actor: Tecnico, servicio: Diagnosticos
) -> DiagnosticoFinalSalida:
    return await servicio.guardar_final(codigo, entrada, actor)


# ----- Orden de trabajo -----


@router.get("/tickets/{codigo}/ordenes", response_model=list[OrdenSalida])
async def ordenes(codigo: str, actor: Tecnico, servicio: Ordenes) -> list[OrdenSalida]:
    return await servicio.listar(codigo, actor)


@router.post("/tickets/{codigo}/ordenes", response_model=OrdenSalida, status_code=201)
async def crear_version(
    codigo: str, entrada: NuevaVersionEntrada, actor: Tecnico, servicio: Ordenes
) -> OrdenSalida:
    return await servicio.crear_version(codigo, entrada.copiar_vigente, actor)


@router.put("/ordenes/{ort_id}/lineas", response_model=OrdenSalida)
async def lineas(ort_id: int, entrada: LineasEntrada, actor: Tecnico, servicio: Ordenes) -> OrdenSalida:
    return await servicio.reemplazar_lineas(ort_id, entrada.lineas, actor)


@router.put("/ordenes/{ort_id}/danio", response_model=OrdenSalida)
async def danio_orden(
    ort_id: int, entrada: DanioOrdenEntrada, actor: Tecnico, servicio: Ordenes
) -> OrdenSalida:
    return await servicio.guardar_danio(ort_id, entrada.danio_encontrado, actor)


@router.post("/ordenes/{ort_id}/enviar", response_model=EnvioOrdenSalida)
async def enviar(ort_id: int, actor: Tecnico, servicio: Ordenes) -> EnvioOrdenSalida:
    return await servicio.enviar(ort_id, actor)


# ----- Avisos al cliente -----


@router.get("/tickets/{codigo}/notificaciones", response_model=list[NotificacionClienteSalida])
async def avisos(
    codigo: str, actor: Tecnico, servicio: Tickets, sesion: Sesion
) -> list[NotificacionClienteSalida]:
    ticket = await servicio.obtener(codigo, actor)
    return [
        notificacion_cliente_salida(a)
        for a in await NotificacionesClienteRepositorio(sesion).del_ticket(ticket.tkt_id)
    ]


@router.post("/notificaciones-cliente/{ncl_id}/reintentar", response_model=NotificacionClienteSalida)
async def reintentar(
    ncl_id: int,
    actor: Tecnico,
    avisos_servicio: Avisos,
    servicio: Tickets,
    a: AdaptadoresDep,
    request: Request,
) -> NotificacionClienteSalida:
    propios = await servicio.tickets.listar(FiltroTickets(tecnico_id=actor.id), 10_000)
    aviso = await avisos_servicio.reintentar(ncl_id, {t.tkt_id for t in propios}, a.canales)
    return notificacion_cliente_salida(aviso)


# ----- PDF de una version (personal) -----

pdf_router = APIRouter(tags=["orden de trabajo"])


@pdf_router.get("/ordenes/{ort_id}/pdf")
async def pdf_orden(
    ort_id: int, actor: Personal, servicio: Ordenes, sesion: Sesion, a: AdaptadoresDep
) -> Response:
    from app.services.ordenes import contexto_pdf

    orden, ticket = await servicio.pdf_personal(ort_id, actor)
    contexto = await contexto_pdf(sesion, orden, ticket)
    contenido = await anyio.to_thread.run_sync(a.pdf.generar, "orden_trabajo.html", contexto)
    nombre = f"{orden.ort_numero}-v{orden.ort_version}.pdf"
    return Response(
        contenido,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )
