"""Respaldo automatico diario en su propia tarea, para no demorar los avisos al cliente."""

import asyncio
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from pathlib import Path

from app.adapters.messaging.puerto import ErrorEnvio, Mensaje
from app.core.config import MINUTOS_REINTENTO_RESPALDO, SEGUNDOS_CICLO_RESPALDOS
from app.core.registro import obtener_logger
from app.core.reloj import ahora, formatear_fecha_hora
from app.db.sesion import fabrica_sesiones
from app.domain.enums import CanalNotificacion
from app.domain.respaldo import programado_vigente, toca_respaldo
from app.repositories.usuarios import UsuariosRepositorio
from app.services.contexto import Adaptadores
from app.services.respaldos import ErrorRespaldo, RespaldosServicio

_log = obtener_logger("respaldos")


class VigilanteRespaldos:
    def __init__(self, servicio: RespaldosServicio, avisar: Callable[[str], Awaitable[None]]) -> None:
        self._servicio = servicio
        self._avisar = avisar
        self._ultimo_intento: datetime | None = None
        self._avisado: datetime | None = None

    async def revisar(self, momento: datetime) -> None:
        if not toca_respaldo(momento, self._servicio.ultimo()):
            return
        espera = timedelta(minutes=MINUTOS_REINTENTO_RESPALDO)
        if self._ultimo_intento is not None and momento - self._ultimo_intento < espera:
            return
        self._ultimo_intento = momento
        try:
            await self._servicio.crear(momento)
        except ErrorRespaldo as error:
            await self._avisar_una_vez(programado_vigente(momento), str(error))

    async def _avisar_una_vez(self, programado: datetime, motivo: str) -> None:
        if self._avisado == programado:
            return
        self._avisado = programado
        try:
            await self._avisar(motivo)
        except Exception:
            _log.exception("No se pudo avisar del respaldo fallido")


class AvisoPorCorreo:
    """Recuerda los correos de los administradores por si la base no responde al momento del fallo."""

    def __init__(self, adaptadores: Adaptadores) -> None:
        self._adaptadores = adaptadores
        self._correos: list[str] = []

    async def actualizar(self) -> None:
        try:
            async with fabrica_sesiones()() as sesion:
                admins = await UsuariosRepositorio(sesion).administradores_activos()
                self._correos = [a.usr_correo for a in admins]
        except Exception:
            _log.warning("No se pudieron leer los correos de los administradores")

    async def __call__(self, motivo: str) -> None:
        await self.actualizar()
        mensaje = Mensaje(
            "No se pudo crear el respaldo de DiagnostIA",
            f"El respaldo automático de la base de datos falló el {formatear_fecha_hora(ahora())}.\n\n"
            f"Motivo: {motivo}\n\nDiagnostIA lo intentará de nuevo cada {MINUTOS_REINTENTO_RESPALDO} minutos. "
            "Los respaldos anteriores no se borraron.",
        )
        for correo in self._correos:
            try:
                await self._adaptadores.canales[CanalNotificacion.CORREO].enviar(correo, mensaje)
            except ErrorEnvio as error:
                _log.warning("No se envió el aviso de respaldo fallido: %s", error)


async def ciclo_respaldos(adaptadores: Adaptadores) -> None:
    cfg = adaptadores.configuracion
    if not cfg.respaldo_ruta:
        return
    servicio = RespaldosServicio(Path(cfg.respaldo_ruta), cfg.database_url)
    aviso = AvisoPorCorreo(adaptadores)
    await aviso.actualizar()
    vigilante = VigilanteRespaldos(servicio, aviso)
    while True:
        try:
            await vigilante.revisar(ahora())
        except Exception:
            _log.exception("Error en el ciclo de respaldos")
        await asyncio.sleep(SEGUNDOS_CICLO_RESPALDOS)
