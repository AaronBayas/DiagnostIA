"""Trabajador en segundo plano (tarea asyncio en el mismo proceso).

- Cola de avisos al cliente con reintentos (1, 5 y 15 min); un aviso nuevo la despierta al instante.
- Vencimiento de confirmaciones de ingreso (cada 5 min).
- Analisis de IA que quedaron pendientes tras un reinicio.
- Limpieza de fotos temporales abandonadas.
- Respaldo diario de la base (tarea aparte, ver respaldos.py).
"""

import asyncio
import contextlib
import time
from datetime import timedelta

from app.core.config import HORAS_VIDA_FOTO_TEMPORAL, SEGUNDOS_CICLO_TRABAJADOR, SEGUNDOS_CICLO_VENCIMIENTOS
from app.core.registro import obtener_logger
from app.core.reloj import ahora
from app.db.sesion import fabrica_sesiones
from app.repositories.confirmaciones import ConfirmacionesRepositorio
from app.services.avisos import AvisosServicio
from app.services.contexto import Adaptadores
from app.services.diagnosticos import cerrar_pendientes_vencidos
from app.workers import senal
from app.workers.respaldos import ciclo_respaldos

_log = obtener_logger("trabajador")


async def procesar_avisos(adaptadores: Adaptadores) -> int:
    async with fabrica_sesiones()() as sesion:
        enviados = await AvisosServicio(sesion, adaptadores.configuracion).procesar_cola(adaptadores.canales)
        await sesion.commit()
        return enviados


async def tareas_periodicas(adaptadores: Adaptadores) -> None:
    async with fabrica_sesiones()() as sesion:
        vencidas = await ConfirmacionesRepositorio(sesion).expirar_vencidas(ahora())
        cerradas = await cerrar_pendientes_vencidos(sesion, adaptadores.configuracion.openai_timeout_s)
        await sesion.commit()
    borradas = await adaptadores.almacenamiento.eliminar_antiguos(
        "temporales", timedelta(hours=HORAS_VIDA_FOTO_TEMPORAL)
    )
    if vencidas or cerradas or borradas:
        _log.info(
            "Mantenimiento: %s confirmaciones vencidas, %s análisis cerrados, %s fotos temporales",
            vencidas,
            cerradas,
            borradas,
        )


async def ciclo(adaptadores: Adaptadores) -> None:
    evento = senal.activar()
    ultima_periodica = 0.0
    while True:
        try:
            await procesar_avisos(adaptadores)
            if time.monotonic() - ultima_periodica >= SEGUNDOS_CICLO_VENCIMIENTOS:
                await tareas_periodicas(adaptadores)
                ultima_periodica = time.monotonic()
        except Exception:
            _log.exception("Error en el ciclo del trabajador")
        # Un aviso nuevo lo despierta al instante; si no, revisa la cola cada SEGUNDOS_CICLO_TRABAJADOR
        await senal.esperar(evento, SEGUNDOS_CICLO_TRABAJADOR)


class Trabajador:
    def __init__(self, adaptadores: Adaptadores) -> None:
        self._adaptadores = adaptadores
        self._tareas: list[asyncio.Task[None]] = []

    def iniciar(self) -> None:
        self._tareas = [
            asyncio.create_task(ciclo(self._adaptadores), name="trabajador-diagnostia"),
            asyncio.create_task(ciclo_respaldos(self._adaptadores), name="respaldos-diagnostia"),
        ]

    async def detener(self) -> None:
        senal.desactivar()
        for tarea in self._tareas:
            tarea.cancel()
        for tarea in self._tareas:
            with contextlib.suppress(asyncio.CancelledError):
                await tarea
