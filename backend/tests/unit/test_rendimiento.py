from datetime import date, datetime, timedelta

from app.core.reloj import ZONA_LOCAL
from app.domain.rendimiento import FilaTicket, Metricas, calcular, rango_anterior, rango_periodo


def local(anio: int, mes: int, dia: int, hora: int = 0, minuto: int = 0) -> datetime:
    return datetime(anio, mes, dia, hora, minuto, tzinfo=ZONA_LOCAL)


def test_rango_dia() -> None:
    assert rango_periodo("dia", date(2026, 11, 20)) == (local(2026, 11, 20), local(2026, 11, 21))


def test_rango_semana_hora_local() -> None:
    desde, hasta = rango_periodo("semana", date(2026, 11, 20))
    assert (desde, hasta) == (local(2026, 11, 16), local(2026, 11, 23))
    domingo_noche = local(2026, 11, 22, 23, 30)
    assert desde <= domingo_noche < hasta


def test_rango_mes_y_anterior() -> None:
    assert rango_periodo("mes", date(2026, 11, 20)) == (local(2026, 11, 1), local(2026, 12, 1))
    assert rango_periodo("mes", date(2026, 12, 5)) == (local(2026, 12, 1), local(2027, 1, 1))
    assert rango_anterior("mes", date(2026, 11, 20)) == (local(2026, 10, 1), local(2026, 11, 1))
    assert rango_anterior("semana", date(2026, 11, 20)) == (local(2026, 11, 9), local(2026, 11, 16))
    assert rango_anterior("dia", date(2026, 11, 1)) == (local(2026, 10, 31), local(2026, 11, 1))


def test_calcula_metricas() -> None:
    desde, hasta = rango_periodo("semana", date(2026, 11, 20))
    momento = local(2026, 11, 20, 12)
    lunes = local(2026, 11, 16, 9)
    filas = [
        # A tiempo: listo en 2 dias, antes de su fecha estimada
        FilaTicket(5, lunes, lunes + timedelta(days=2), None, lunes + timedelta(days=4)),
        # Tarde: listo despues de su fecha estimada
        FilaTicket(5, lunes, lunes + timedelta(days=3), None, lunes + timedelta(days=1)),
        # Abierto y con la fecha estimada vencida
        FilaTicket(5, lunes, None, None, lunes + timedelta(days=2)),
        # Cancelado de otro tecnico
        FilaTicket(7, lunes, None, lunes + timedelta(hours=5), lunes + timedelta(days=4)),
    ]
    resultado = calcular(filas, desde, hasta, momento)
    cinco = resultado[5]
    assert (cinco.asignados, cinco.finalizados, cinco.a_tiempo) == (3, 2, 1)
    assert cinco.porcentaje_a_tiempo == 50.0
    assert (cinco.activos, cinco.atrasados, cinco.cancelados) == (1, 1, 0)
    assert cinco.promedio_segundos == timedelta(days=2.5).total_seconds()
    siete = resultado[7]
    assert (siete.asignados, siete.cancelados, siete.activos, siete.finalizados) == (1, 1, 0, 0)


def test_fuera_del_periodo_solo_cuenta_lo_abierto() -> None:
    desde, hasta = rango_periodo("semana", date(2026, 11, 20))
    antes = local(2026, 11, 2, 9)
    filas = [
        FilaTicket(5, antes, antes + timedelta(days=1), None, antes + timedelta(days=4)),
        FilaTicket(5, antes, None, None, local(2026, 11, 30)),
    ]
    cinco = calcular(filas, desde, hasta, local(2026, 11, 20, 12))[5]
    assert (cinco.asignados, cinco.finalizados, cinco.activos, cinco.atrasados) == (0, 0, 1, 0)


def test_sin_finalizados_no_divide() -> None:
    vacio = Metricas()
    assert vacio.porcentaje_a_tiempo is None
    assert vacio.promedio_segundos is None


def test_sin_fecha_estimada() -> None:
    desde, hasta = rango_periodo("semana", date(2026, 11, 20))
    lunes = local(2026, 11, 16, 9)
    filas = [
        FilaTicket(5, lunes, None, None, None),
        FilaTicket(5, lunes, lunes + timedelta(days=1), None, None),
    ]
    cinco = calcular(filas, desde, hasta, local(2026, 11, 20, 12))[5]
    assert (cinco.atrasados, cinco.a_tiempo, cinco.finalizados) == (0, 0, 1)
    assert cinco.porcentaje_a_tiempo == 0.0
