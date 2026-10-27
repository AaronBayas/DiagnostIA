"""Rutas publicas: portal del cliente, confirmacion de ingreso y salud."""

import anyio
from fastapi import APIRouter, Request, Response

from app.api.deps import (
    COOKIE_PUBLICA,
    RUTA_PUBLICA,
    AdaptadoresDep,
    Publico,
    Sesion,
    TicketPublico,
    Tickets,
    emitir_sesion_publica,
    ip_cliente,
)
from app.db.sesion import comprobar_bd
from app.schemas.comun import Ok
from app.schemas.paneles import (
    AceptarIngresoEntrada,
    ConfiguracionPublica,
    ConfirmacionPublicaSalida,
    ConsultaEntrada,
    ConsultaSalida,
    RespuestaOrdenEntrada,
    SeguimientoSalida,
    TerminosSalida,
)
from app.services.ordenes import contexto_pdf

router = APIRouter(prefix="/publico", tags=["portal publico"])
confirmaciones_router = APIRouter(prefix="/confirmaciones", tags=["confirmacion de ingreso"])
salud_router = APIRouter(tags=["salud"])


@router.get("/configuracion", response_model=ConfiguracionPublica)
async def configuracion(servicio: Publico) -> ConfiguracionPublica:
    return await servicio.configuracion()


@router.get("/terminos", response_model=TerminosSalida)
async def terminos(servicio: Publico) -> TerminosSalida:
    return await servicio.terminos()


@router.post("/consultas", response_model=ConsultaSalida)
async def consultar(
    entrada: ConsultaEntrada, request: Request, respuesta: Response, servicio: Publico
) -> ConsultaSalida:
    ticket = await servicio.consultar(entrada.codigo, entrada.ultimos4, ip_cliente(request))
    emitir_sesion_publica(respuesta, ticket.tkt_id)
    return ConsultaSalida(codigo=ticket.tkt_codigo_seguimiento)


@router.get("/seguimiento", response_model=SeguimientoSalida)
async def seguimiento(tkt_id: TicketPublico, servicio: Publico, tickets: Tickets) -> SeguimientoSalida:
    return await servicio.seguimiento(tkt_id, tickets)


@router.post("/ordenes/{version}/respuesta", response_model=SeguimientoSalida)
async def responder(
    version: int, entrada: RespuestaOrdenEntrada, tkt_id: TicketPublico, servicio: Publico, tickets: Tickets
) -> SeguimientoSalida:
    await servicio.responder(tkt_id, version, entrada.decision)
    return await servicio.seguimiento(tkt_id, tickets)


@router.get("/ordenes/{version}/pdf")
async def pdf(
    version: int, tkt_id: TicketPublico, servicio: Publico, sesion: Sesion, a: AdaptadoresDep
) -> Response:
    orden, ticket = await servicio.orden_aceptada(tkt_id, version)
    contenido = await anyio.to_thread.run_sync(
        a.pdf.generar, "orden_trabajo.html", await contexto_pdf(sesion, orden, ticket)
    )
    nombre = f"orden-trabajo-{ticket.tkt_codigo_seguimiento}-v{version}.pdf"
    return Response(
        contenido,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
    )


@router.post("/salir", response_model=Ok)
async def salir(respuesta: Response) -> Ok:
    respuesta.delete_cookie(COOKIE_PUBLICA, path=RUTA_PUBLICA)
    return Ok()


@confirmaciones_router.get("/{token}", response_model=ConfirmacionPublicaSalida)
async def ver_confirmacion(token: str, servicio: Publico) -> ConfirmacionPublicaSalida:
    return await servicio.ver_confirmacion(token)


@confirmaciones_router.post("/{token}/aceptar", response_model=Ok)
async def aceptar_ingreso(token: str, _: AceptarIngresoEntrada, request: Request, servicio: Publico) -> Ok:
    await servicio.aceptar_ingreso(token, ip_cliente(request))
    return Ok()


@salud_router.get("/salud")
async def salud() -> dict[str, str]:
    return {"api": "ok", "bd": "ok" if await comprobar_bd() else "error"}
