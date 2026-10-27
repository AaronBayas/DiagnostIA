"""Maquina de estados del ticket (patron State con tabla de transiciones, RN-12 y RN-13)."""

from dataclasses import dataclass

from app.domain.enums import EstadoOrdenTrabajo, EstadoReparacion

E = EstadoReparacion

# Avance normal del tecnico: un paso por vez
SIGUIENTE: dict[EstadoReparacion, EstadoReparacion] = {
    E.RECIBIDO: E.DIAGNOSTICO,
    E.DIAGNOSTICO: E.EN_REPARACION,
    E.EN_REPARACION: E.PRUEBAS,
    E.PRUEBAS: E.LISTO,
}

TRANSICIONES: dict[EstadoReparacion, frozenset[EstadoReparacion]] = {
    E.RECIBIDO: frozenset({E.DIAGNOSTICO}),
    E.DIAGNOSTICO: frozenset({E.EN_REPARACION, E.CANCELADO}),
    E.EN_REPARACION: frozenset({E.PRUEBAS, E.CANCELADO}),
    E.PRUEBAS: frozenset({E.LISTO}),
    E.LISTO: frozenset(),
    E.CANCELADO: frozenset(),
}

ESTADOS_FINALES = frozenset({E.LISTO, E.CANCELADO})
ESTADOS_ACTIVOS = frozenset(set(E) - ESTADOS_FINALES)
REQUIEREN_AUTORIZACION = frozenset({E.EN_REPARACION, E.PRUEBAS})
ESTADOS_CON_ORDEN = frozenset({E.DIAGNOSTICO, E.EN_REPARACION})
ESTADOS_CON_IA = frozenset({E.RECIBIDO, E.DIAGNOSTICO})
ORDEN_ETAPAS = (E.RECIBIDO, E.DIAGNOSTICO, E.EN_REPARACION, E.PRUEBAS, E.LISTO)


@dataclass(frozen=True)
class EvaluacionAvance:
    permitido: bool
    siguiente: EstadoReparacion | None
    motivo: str | None = None


def transicion_valida(actual: EstadoReparacion, nuevo: EstadoReparacion) -> bool:
    return nuevo in TRANSICIONES[actual]


def evaluar_avance(
    actual: EstadoReparacion,
    ultima_orden_enviada: EstadoOrdenTrabajo | None,
    tiene_diagnostico_final: bool,
) -> EvaluacionAvance:
    """Dice si el tecnico puede avanzar y, si no, que falta (texto visible bajo el boton)."""
    siguiente = SIGUIENTE.get(actual)
    if siguiente is None:
        return EvaluacionAvance(False, None, "El ticket ya terminó su ciclo.")
    if siguiente in REQUIEREN_AUTORIZACION and ultima_orden_enviada != EstadoOrdenTrabajo.ACEPTADA:
        if ultima_orden_enviada == EstadoOrdenTrabajo.ENVIADA:
            motivo = "Esperando que el cliente acepte la orden de trabajo"
        elif not tiene_diagnostico_final:
            motivo = "Registra el diagnóstico final"
        else:
            motivo = "Envía una orden de trabajo y espera su aceptación"
        return EvaluacionAvance(False, siguiente, motivo)
    return EvaluacionAvance(True, siguiente)
