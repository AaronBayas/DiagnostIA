import pytest

from app.domain.enums import EstadoOrdenTrabajo as O
from app.domain.enums import EstadoReparacion as E
from app.domain.estado_ticket import evaluar_avance, transicion_valida


@pytest.mark.parametrize(
    ("actual", "nuevo", "valida"),
    [
        (E.RECIBIDO, E.DIAGNOSTICO, True),
        (E.DIAGNOSTICO, E.EN_REPARACION, True),
        (E.EN_REPARACION, E.PRUEBAS, True),
        (E.PRUEBAS, E.LISTO, True),
        (E.DIAGNOSTICO, E.CANCELADO, True),
        (E.EN_REPARACION, E.CANCELADO, True),
        (E.RECIBIDO, E.EN_REPARACION, False),
        (E.RECIBIDO, E.CANCELADO, False),
        (E.PRUEBAS, E.CANCELADO, False),
        (E.LISTO, E.RECIBIDO, False),
        (E.CANCELADO, E.DIAGNOSTICO, False),
    ],
)
def test_transiciones(actual: E, nuevo: E, valida: bool) -> None:
    assert transicion_valida(actual, nuevo) is valida


def test_recibido_avanza_sin_orden() -> None:
    evaluacion = evaluar_avance(E.RECIBIDO, None, False)
    assert evaluacion.permitido and evaluacion.siguiente == E.DIAGNOSTICO


def test_no_se_repara_sin_autorizacion() -> None:
    assert evaluar_avance(E.DIAGNOSTICO, None, False).motivo == "Registra el diagnóstico final"
    assert (
        evaluar_avance(E.DIAGNOSTICO, None, True).motivo
        == "Envía una orden de trabajo y espera su aceptación"
    )
    assert (
        evaluar_avance(E.DIAGNOSTICO, O.ENVIADA, True).motivo
        == "Esperando que el cliente acepte la orden de trabajo"
    )
    assert evaluar_avance(E.DIAGNOSTICO, O.ACEPTADA, True).permitido


def test_pruebas_exige_ultima_orden_aceptada() -> None:
    assert not evaluar_avance(E.EN_REPARACION, O.ENVIADA, True).permitido
    assert evaluar_avance(E.EN_REPARACION, O.ACEPTADA, True).permitido


def test_finales_no_avanzan() -> None:
    assert not evaluar_avance(E.LISTO, O.ACEPTADA, True).permitido
    assert evaluar_avance(E.CANCELADO, O.RECHAZADA, True).siguiente is None
