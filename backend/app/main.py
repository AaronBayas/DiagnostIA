"""Crea la aplicacion FastAPI: middlewares, routers y ciclo de vida."""

import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

from app.adapters.ai import crear_diagnostico_ia
from app.adapters.messaging.canales import crear_canales
from app.adapters.pdf.generador import GeneradorWeasyPrint
from app.adapters.storage.almacenamiento import Almacenamiento, AlmacenamientoBD, DiscoLocal
from app.api.v1 import admin, auth, publico, tecnico
from app.core.config import Configuracion, obtener_configuracion
from app.core.errores import registrar_manejadores
from app.core.registro import configurar_logs, id_peticion, obtener_logger
from app.db.sesion import cerrar_motor, comprobar_bd, fabrica_sesiones
from app.services.contexto import Adaptadores
from app.workers.trabajador import Trabajador

PREFIJO = "/api/v1"
METODOS_ESCRITURA = {"POST", "PUT", "PATCH", "DELETE"}
CSP = (
    "default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; "
    "base-uri 'self'; form-action 'self'"
)
_log = obtener_logger("api")


def crear_adaptadores(cfg: Configuracion) -> Adaptadores:
    disco = DiscoLocal(cfg.almacenamiento_ruta)
    # bd: Neon con copia en el disco (por defecto); disco: solo este equipo
    almacenamiento: Almacenamiento = (
        AlmacenamientoBD(fabrica=fabrica_sesiones(), disco_fallback=disco)
        if cfg.almacenamiento_proveedor == "bd"
        else disco
    )

    return Adaptadores(
        configuracion=cfg,
        ia=crear_diagnostico_ia(),
        canales=crear_canales(cfg),
        almacenamiento=almacenamiento,
        pdf=GeneradorWeasyPrint(),
    )


def crear_app(adaptadores: Adaptadores | None = None, con_trabajador: bool = True) -> FastAPI:
    cfg = obtener_configuracion()
    configurar_logs()

    @asynccontextmanager
    async def ciclo_vida(app: FastAPI) -> AsyncIterator[None]:
        app.state.adaptadores = adaptadores or crear_adaptadores(cfg)
        if not await comprobar_bd():
            _log.error("No hay conexión con PostgreSQL (revisa DATABASE_URL)")
        else:
            if isinstance(app.state.adaptadores.almacenamiento, AlmacenamientoBD):
                try:
                    subidos = await app.state.adaptadores.almacenamiento.sincronizar_desde_disco(
                        cfg.almacenamiento_ruta
                    )
                    if subidos > 0:
                        _log.info(f"Sincronizados {subidos} archivos locales en Neon")
                except Exception as error:
                    _log.warning(f"No se pudo sincronizar archivos locales con Neon: {error}")
        trabajador = Trabajador(app.state.adaptadores)
        if con_trabajador:
            trabajador.iniciar()
        yield
        await trabajador.detener()
        await cerrar_motor()

    documentacion = not cfg.es_produccion
    app = FastAPI(
        title="DiagnostIA API",
        version="1.0.0",
        lifespan=ciclo_vida,
        docs_url="/api/docs" if documentacion else None,
        redoc_url=None,
        openapi_url="/api/openapi.json" if documentacion else None,
    )
    registrar_manejadores(app)
    _middlewares(app)
    for router in (
        auth.router,
        admin.router,
        tecnico.router,
        tecnico.pdf_router,
        publico.router,
        publico.confirmaciones_router,
        publico.salud_router,
    ):
        app.include_router(router, prefix=PREFIJO)
    return app


def _middlewares(app: FastAPI) -> None:
    @app.middleware("http")
    async def seguridad(request: Request, siguiente: Callable[[Request], Awaitable[Response]]) -> Response:
        token = id_peticion.set(request.headers.get("x-request-id") or uuid.uuid4().hex[:16])
        try:
            if (
                request.method in METODOS_ESCRITURA
                and request.headers.get("x-requested-with") != "DiagnostIA"
            ):
                return JSONResponse(
                    {"error": {"codigo": "CSRF", "mensaje": "Solicitud no permitida.", "campo": None}},
                    status_code=403,
                )
            respuesta = await siguiente(request)
        finally:
            id_peticion.reset(token)
        respuesta.headers["X-Content-Type-Options"] = "nosniff"
        respuesta.headers["Referrer-Policy"] = "same-origin"
        respuesta.headers["Permissions-Policy"] = "camera=(self), microphone=(), geolocation=()"
        respuesta.headers["X-Frame-Options"] = "DENY"
        if not request.url.path.startswith("/api/docs"):
            respuesta.headers["Content-Security-Policy"] = CSP
        return respuesta


app = crear_app()
