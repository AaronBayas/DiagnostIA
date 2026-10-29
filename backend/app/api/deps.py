"""Dependencias de FastAPI: sesion de BD, usuario actual, guardas por rol y servicios."""

from collections.abc import Awaitable, Callable
from datetime import timedelta
from typing import Annotated, Any

from fastapi import Depends, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import MINUTOS_SESION_PUBLICA, obtener_configuracion
from app.core.errores import NoAutenticadoError, PermisoError
from app.core.seguridad import crear_jwt, leer_jwt, sello_contrasena
from app.db.sesion import obtener_sesion
from app.domain.enums import CanalNotificacion, EstadoRegistro, RolUsuario
from app.models import Usuario
from app.services.alertas import AlertasServicio, Origen, describir_navegador
from app.services.auth import AuthServicio
from app.services.avisos import AvisosServicio
from app.services.contexto import Actor, Adaptadores
from app.services.diagnosticos import DiagnosticosServicio
from app.services.ingreso import IngresoServicio
from app.services.ordenes import OrdenesServicio
from app.services.publico import PublicoServicio
from app.services.tecnicos import TecnicosServicio
from app.services.tickets import TicketsServicio

COOKIE_ACCESO = "dg_access"
COOKIE_RENOVACION = "dg_refresh"
COOKIE_PUBLICA = "dg_publico"
RUTA_PUBLICA = "/api/v1/publico"

Sesion = Annotated[AsyncSession, Depends(obtener_sesion)]


def obtener_adaptadores(request: Request) -> Adaptadores:
    adaptadores: Adaptadores = request.app.state.adaptadores
    return adaptadores


AdaptadoresDep = Annotated[Adaptadores, Depends(obtener_adaptadores)]


def ip_cliente(request: Request) -> str:
    """IP real del cliente. X-Forwarded-For solo se respeta si viene de un proxy de confianza
    (uvicorn --proxy-headers con FORWARDED_ALLOW_IPS); nunca se lee la cabecera directamente."""
    return request.client.host if request.client else "0.0.0.0"  # noqa: S104


def origen_peticion(request: Request) -> Origen:
    return Origen(ip_cliente(request), describir_navegador(request.headers.get("user-agent")))


OrigenPeticion = Annotated[Origen, Depends(origen_peticion)]


# ----- Sesion del personal -----


def emitir_sesion(respuesta: Response, usuario: Usuario) -> None:
    cfg = obtener_configuracion()
    datos = {
        "sub": str(usuario.usr_id),
        "rol": usuario.usr_rol.value,
        "sello": sello_contrasena(usuario.usr_fecha_cambio_contrasena),
    }
    acceso = crear_jwt({**datos, "tipo": "acceso"}, timedelta(minutes=cfg.jwt_min_acceso))
    renovacion = crear_jwt({**datos, "tipo": "renovacion"}, timedelta(hours=cfg.jwt_horas_renovacion))
    comunes: dict[str, Any] = {"httponly": True, "secure": cfg.es_produccion, "samesite": "strict"}
    respuesta.set_cookie(COOKIE_ACCESO, acceso, max_age=cfg.jwt_min_acceso * 60, path="/api", **comunes)
    respuesta.set_cookie(
        COOKIE_RENOVACION, renovacion, max_age=cfg.jwt_horas_renovacion * 3600, path="/api/v1/auth", **comunes
    )


def cerrar_sesion(respuesta: Response) -> None:
    respuesta.delete_cookie(COOKIE_ACCESO, path="/api")
    respuesta.delete_cookie(COOKIE_RENOVACION, path="/api/v1/auth")


async def usuario_de_token(sesion: AsyncSession, token: str | None, tipo: str) -> Usuario:
    carga = leer_jwt(token, tipo) if token else None
    if carga is None:
        raise NoAutenticadoError("Tu sesión terminó. Ingresa de nuevo.", "SESION_EXPIRADA")
    usuario = await sesion.get(Usuario, int(carga["sub"]))
    if usuario is None or usuario.usr_estado != EstadoRegistro.ACTIVO:
        raise NoAutenticadoError(
            "Tu cuenta está desactivada. Contacta al administrador", "CUENTA_DESACTIVADA"
        )
    if carga.get("sello") != sello_contrasena(usuario.usr_fecha_cambio_contrasena):
        raise NoAutenticadoError("Tu contraseña cambió. Ingresa de nuevo.", "SESION_REVOCADA")
    return usuario


async def usuario_autenticado(request: Request, sesion: Sesion) -> Usuario:
    return await usuario_de_token(sesion, request.cookies.get(COOKIE_ACCESO), "acceso")


UsuarioAutenticado = Annotated[Usuario, Depends(usuario_autenticado)]


def requiere_rol(
    *roles: RolUsuario, permitir_cambio_pendiente: bool = False
) -> Callable[..., Awaitable[Actor]]:
    """Guarda por rol. Mientras la contrasena sea provisional, solo se permite cambiarla (HU-02)."""

    async def _guarda(usuario: UsuarioAutenticado) -> Actor:
        if usuario.usr_rol not in roles:
            raise PermisoError("No tienes acceso a esta sección", "SIN_PERMISO")
        if usuario.usr_debe_cambiar_contrasena and not permitir_cambio_pendiente:
            raise PermisoError(
                "Cambia tu contraseña provisional para continuar.", "CAMBIO_CONTRASENA_PENDIENTE"
            )
        return Actor(usuario)

    _guarda.requiere_rol = roles  # type: ignore[attr-defined]
    return _guarda


TODO_PERSONAL = (RolUsuario.ADMINISTRADOR, RolUsuario.TECNICO)
Personal = Annotated[Actor, Depends(requiere_rol(*TODO_PERSONAL))]
PersonalPendiente = Annotated[Actor, Depends(requiere_rol(*TODO_PERSONAL, permitir_cambio_pendiente=True))]
Administrador = Annotated[Actor, Depends(requiere_rol(RolUsuario.ADMINISTRADOR))]
Tecnico = Annotated[Actor, Depends(requiere_rol(RolUsuario.TECNICO))]


# ----- Sesion publica (portal del cliente) -----


def emitir_sesion_publica(respuesta: Response, tkt_id: int) -> None:
    cfg = obtener_configuracion()
    token = crear_jwt({"tipo": "publico", "tkt": tkt_id}, timedelta(minutes=MINUTOS_SESION_PUBLICA))
    respuesta.set_cookie(
        COOKIE_PUBLICA,
        token,
        max_age=MINUTOS_SESION_PUBLICA * 60,
        path=RUTA_PUBLICA,
        httponly=True,
        secure=cfg.es_produccion,
        samesite="strict",
    )


def ticket_publico(request: Request) -> int:
    token = request.cookies.get(COOKIE_PUBLICA)
    carga = leer_jwt(token, "publico") if token else None
    if carga is None:
        raise NoAutenticadoError("Tu consulta terminó. Ingresa tu código otra vez.", "SESION_PUBLICA")
    return int(carga["tkt"])


TicketPublico = Annotated[int, Depends(ticket_publico)]


# ----- Servicios -----


def servicio_auth(sesion: Sesion, a: AdaptadoresDep) -> AuthServicio:
    alertas = AlertasServicio(sesion, a.configuracion, a.canales.get(CanalNotificacion.CORREO))
    return AuthServicio(sesion, alertas)


Acceso = Annotated[AuthServicio, Depends(servicio_auth)]


def servicio_avisos(sesion: Sesion, a: AdaptadoresDep) -> AvisosServicio:
    return AvisosServicio(sesion, a.configuracion)


Avisos = Annotated[AvisosServicio, Depends(servicio_avisos)]


def servicio_tickets(sesion: Sesion, avisos: Avisos) -> TicketsServicio:
    return TicketsServicio(sesion, avisos)


Tickets = Annotated[TicketsServicio, Depends(servicio_tickets)]


def servicio_tecnicos(sesion: Sesion, avisos: Avisos, a: AdaptadoresDep) -> TecnicosServicio:
    return TecnicosServicio(sesion, avisos, a.canales[CanalNotificacion.CORREO])


def servicio_ingreso(sesion: Sesion, a: AdaptadoresDep, avisos: Avisos) -> IngresoServicio:
    return IngresoServicio(sesion, a, avisos)


def servicio_diagnosticos(sesion: Sesion, tickets: Tickets) -> DiagnosticosServicio:
    return DiagnosticosServicio(sesion, tickets)


def servicio_ordenes(sesion: Sesion, tickets: Tickets, avisos: Avisos) -> OrdenesServicio:
    return OrdenesServicio(sesion, tickets, avisos)


def servicio_publico(sesion: Sesion, avisos: Avisos) -> PublicoServicio:
    return PublicoServicio(sesion, avisos)


Tecnicos = Annotated[TecnicosServicio, Depends(servicio_tecnicos)]
Ingreso = Annotated[IngresoServicio, Depends(servicio_ingreso)]
Diagnosticos = Annotated[DiagnosticosServicio, Depends(servicio_diagnosticos)]
Ordenes = Annotated[OrdenesServicio, Depends(servicio_ordenes)]
Publico = Annotated[PublicoServicio, Depends(servicio_publico)]
