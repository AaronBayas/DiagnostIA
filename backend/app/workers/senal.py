"""Senal para despertar al trabajador apenas se confirma un aviso nuevo.

Sin ella, un aviso espera hasta el siguiente ciclo (SEGUNDOS_CICLO_TRABAJADOR). El ciclo sigue
existiendo como respaldo: reintentos, avisos creados desde otro proceso y fallos de la senal.
"""

import asyncio
import contextlib

_evento: asyncio.Event | None = None


def activar() -> asyncio.Event:
    """La crea el trabajador al iniciar, dentro de su bucle de eventos."""
    global _evento
    _evento = asyncio.Event()
    return _evento


def desactivar() -> None:
    global _evento
    _evento = None


def despertar() -> None:
    if _evento is not None:
        _evento.set()


async def esperar(evento: asyncio.Event, segundos: float) -> None:
    """Duerme hasta `segundos` o hasta que llegue un aviso nuevo, lo que ocurra primero."""
    with contextlib.suppress(TimeoutError):
        await asyncio.wait_for(evento.wait(), segundos)
    evento.clear()
