"""Reloj de la aplicacion: UTC en la base, America/Guayaquil en la presentacion."""

from datetime import UTC, datetime
from zoneinfo import ZoneInfo

ZONA_LOCAL = ZoneInfo("America/Guayaquil")

MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")


def ahora() -> datetime:
    return datetime.now(UTC)


def a_local(momento: datetime) -> datetime:
    return momento.astimezone(ZONA_LOCAL)


def formatear_fecha_hora(momento: datetime) -> str:
    """RNF-18: '14 jun 2026 · 09:24'."""
    local = a_local(momento)
    return f"{local.day} {MESES[local.month - 1]} {local.year} · {local:%H:%M}"


def formatear_fecha(momento: datetime) -> str:
    local = a_local(momento)
    return f"{local.day} {MESES[local.month - 1]} {local.year}"
