"""Rendimiento de tecnicos por periodo (dia, semana de lunes a domingo, mes), en hora local."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Literal

from app.core.reloj import ZONA_LOCAL

Periodo = Literal["dia", "semana", "mes"]


def _inicio(dia: date) -> datetime:
    return datetime.combine(dia, time.min, ZONA_LOCAL)


def _primero_mes_siguiente(dia: date) -> date:
    return date(dia.year + dia.month // 12, dia.month % 12 + 1, 1)


def rango_periodo(periodo: Periodo, dia: date) -> tuple[datetime, datetime]:
    """Inicio inclusivo y fin exclusivo del periodo que contiene `dia`."""
    if periodo == "dia":
        return _inicio(dia), _inicio(dia + timedelta(days=1))
    if periodo == "semana":
        lunes = dia - timedelta(days=dia.weekday())
        return _inicio(lunes), _inicio(lunes + timedelta(days=7))
    primero = dia.replace(day=1)
    return _inicio(primero), _inicio(_primero_mes_siguiente(primero))


def rango_anterior(periodo: Periodo, dia: date) -> tuple[datetime, datetime]:
    desde, _ = rango_periodo(periodo, dia)
    return rango_periodo(periodo, desde.date() - timedelta(days=1))


@dataclass(frozen=True)
class FilaTicket:
    tecnico_id: int
    creado: datetime
    listo: datetime | None
    cancelado: datetime | None
    estimada_listo: datetime | None

    @property
    def abierto(self) -> bool:
        return self.listo is None and self.cancelado is None


@dataclass
class Metricas:
    asignados: int = 0
    finalizados: int = 0
    activos: int = 0
    atrasados: int = 0
    a_tiempo: int = 0
    cancelados: int = 0
    segundos_reparacion: float = 0.0

    @property
    def porcentaje_a_tiempo(self) -> float | None:
        return round(100 * self.a_tiempo / self.finalizados, 1) if self.finalizados else None

    @property
    def promedio_segundos(self) -> float | None:
        return self.segundos_reparacion / self.finalizados if self.finalizados else None


def _sumar(m: Metricas, f: FilaTicket, desde: datetime, hasta: datetime, momento: datetime) -> None:
    if desde <= f.creado < hasta:
        m.asignados += 1
    if f.listo is not None and desde <= f.listo < hasta:
        m.finalizados += 1
        m.segundos_reparacion += (f.listo - f.creado).total_seconds()
        if f.estimada_listo is not None and f.listo <= f.estimada_listo:
            m.a_tiempo += 1
    if f.cancelado is not None and desde <= f.cancelado < hasta:
        m.cancelados += 1
    if f.abierto:
        m.activos += 1
        if f.estimada_listo is not None and f.estimada_listo < momento:
            m.atrasados += 1


def calcular(
    filas: Iterable[FilaTicket], desde: datetime, hasta: datetime, momento: datetime
) -> dict[int, Metricas]:
    resultado: dict[int, Metricas] = defaultdict(Metricas)
    for fila in filas:
        _sumar(resultado[fila.tecnico_id], fila, desde, hasta, momento)
    return dict(resultado)
