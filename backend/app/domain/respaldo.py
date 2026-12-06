"""Cuando toca respaldar la base y como se llama cada respaldo (hora de Ecuador)."""

from datetime import datetime, time, timedelta

from app.core.config import HORA_RESPALDO
from app.core.reloj import ZONA_LOCAL, a_local

_FORMATO = "diagnostia_%Y-%m-%d_%H%M%S.dump"


def nombre_respaldo(momento: datetime) -> str:
    return a_local(momento).strftime(_FORMATO)


def fecha_de_nombre(nombre: str) -> datetime | None:
    try:
        return datetime.strptime(nombre, _FORMATO).replace(tzinfo=ZONA_LOCAL)
    except ValueError:
        return None


def programado_vigente(momento: datetime) -> datetime:
    """La ultima hora programada que ya paso: hoy a las 22:00 o, si aun no llega, ayer."""
    local = a_local(momento)
    hoy = datetime.combine(local.date(), time(HORA_RESPALDO), ZONA_LOCAL)
    return hoy if local >= hoy else hoy - timedelta(days=1)


def toca_respaldo(momento: datetime, ultimo: datetime | None) -> bool:
    """Tambien cubre el respaldo perdido si el equipo estaba apagado a esa hora."""
    return ultimo is None or ultimo < programado_vigente(momento)
