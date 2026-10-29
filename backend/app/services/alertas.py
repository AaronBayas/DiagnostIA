"""Correos de seguridad al personal: recuperacion de contrasena, nuevo acceso, bloqueo y cambio de contrasena.

Se envian sin esperar al proveedor de correo: el inicio de sesion no se demora, un fallo del proveedor no
impide entrar y "olvide mi contrasena" responde igual de rapido exista o no la cuenta. No pasan por la cola
de avisos porque esa tabla es de clientes y el enlace de recuperacion no debe guardarse.
"""

import asyncio
import re
from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.messaging.plantillas import PlantillaMensaje, mensaje_personal
from app.adapters.messaging.puerto import CanalMensajes, ErrorEnvio, Mensaje
from app.core.config import Configuracion
from app.core.registro import obtener_logger
from app.core.reloj import ahora, formatear_fecha_hora
from app.models import Usuario
from app.repositories.catalogos import CatalogosRepositorio
from app.services.avisos import contexto_base

_log = obtener_logger("alertas")
_pendientes: set[asyncio.Task[None]] = set()

# El orden importa: Edge y Opera tambien dicen "Chrome", y Chrome tambien dice "Safari".
_NAVEGADORES = (
    ("Edg/", "Edge"),
    ("OPR/", "Opera"),
    ("Firefox/", "Firefox"),
    ("Chrome/", "Chrome"),
    ("Safari/", "Safari"),
)
_SISTEMAS = (
    ("Android", "Android"),
    ("iPhone", "iOS"),
    ("iPad", "iPadOS"),
    ("Windows", "Windows"),
    ("Mac OS", "macOS"),
    ("Linux", "Linux"),
)


@dataclass(frozen=True)
class Origen:
    """Desde donde llega la peticion: IP y navegador legible."""

    ip: str
    navegador: str


def describir_navegador(agente: str | None) -> str:
    """'Chrome en Windows'. Sin version, para no avisar de un equipo nuevo cada vez que el navegador se actualiza."""
    agente = agente or ""
    navegador = next((n for clave, n in _NAVEGADORES if clave in agente), None)
    sistema = next((s for clave, s in _SISTEMAS if clave in agente), None)
    if navegador and sistema:
        return f"{navegador} en {sistema}"
    return navegador or sistema or (re.sub(r"\s+", " ", agente)[:60] or "Desconocido")


async def esperar_envios() -> None:
    """Espera los correos en curso (pruebas y cierre ordenado)."""
    while _pendientes:
        await asyncio.gather(*list(_pendientes))


async def _enviar(correo: CanalMensajes, destinatario: str, mensaje: Mensaje, usr_id: int) -> None:
    try:
        await correo.enviar(destinatario, mensaje)
    except ErrorEnvio as error:
        _log.warning("No se envió '%s' al usuario %s: %s", mensaje.asunto, usr_id, error)


class AlertasServicio:
    def __init__(
        self, sesion: AsyncSession, configuracion: Configuracion, correo: CanalMensajes | None
    ) -> None:
        """Sin canal de correo (datos de demostracion, pruebas unitarias) no se envia nada."""
        self.catalogos = CatalogosRepositorio(sesion)
        self.cfg_app = configuracion
        self.correo = correo

    async def enviar(
        self, usuario: Usuario, plantilla: PlantillaMensaje, origen: Origen, token: str = "", vence: str = ""
    ) -> None:
        if self.correo is None:
            return
        cfg = await self.catalogos.configuracion()
        contexto = contexto_base(cfg, self.cfg_app.app_url_publica, usuario.usr_nombres)
        contexto.usuario = usuario.usr_nombre_usuario
        contexto.momento = formatear_fecha_hora(ahora())
        contexto.ip, contexto.navegador = origen.ip, origen.navegador
        contexto.token, contexto.fecha_expiracion = token, vence
        tarea = asyncio.create_task(
            _enviar(self.correo, usuario.usr_correo, mensaje_personal(plantilla, contexto), usuario.usr_id)
        )
        _pendientes.add(tarea)
        tarea.add_done_callback(_pendientes.discard)
