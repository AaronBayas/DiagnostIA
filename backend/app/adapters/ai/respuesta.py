"""Validacion y posproceso de la respuesta del modelo (seccion 12, Posproceso)."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, ValidationError

from app.adapters.ai.puerto import ErrorAnalisisIA, Referencia

MENSAJE_FORMATO = "La respuesta de la IA no tuvo el formato esperado"


class _ReferenciaModelo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipo: Literal["VIDEO", "ARTICULO"]
    titulo: str
    url: str
    fuente: str


class _RespuestaModelo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    danio_sugerido: str
    procedimiento_sugerido: str
    confianza: float
    referencias: list[_ReferenciaModelo]


def interpretar_respuesta(datos: dict[str, Any]) -> tuple[str, str, float, list[Referencia]]:
    try:
        modelo = _RespuestaModelo.model_validate(datos)
    except ValidationError as error:
        raise ErrorAnalisisIA(MENSAJE_FORMATO) from error
    if not modelo.danio_sugerido.strip() or not modelo.procedimiento_sugerido.strip():
        raise ErrorAnalisisIA(MENSAJE_FORMATO)
    confianza = min(1.0, max(0.0, modelo.confianza))
    vistas: set[str] = set()
    referencias: list[Referencia] = []
    for r in modelo.referencias[:4]:
        if r.url.lower().startswith("http") and r.url not in vistas:
            vistas.add(r.url)
            referencias.append(Referencia(r.tipo, r.titulo[:255], r.url, r.fuente[:100]))
    return modelo.danio_sugerido.strip(), modelo.procedimiento_sugerido.strip(), confianza, referencias
