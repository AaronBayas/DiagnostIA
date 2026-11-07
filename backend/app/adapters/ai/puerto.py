"""Puerto del servicio de diagnostico por IA."""

from dataclasses import dataclass, field
from typing import Any, Protocol

from app.domain.enums import TipoAnalisisIA


@dataclass(frozen=True)
class ImagenAnalisis:
    zona: str
    contenido: bytes
    tipo_mime: str


@dataclass(frozen=True)
class SolicitudAnalisis:
    tipo: TipoAnalisisIA
    tipo_equipo: str
    marca: str
    modelo: str | None
    color: str | None
    sintomas: str
    danio_reportado: str | None = None
    condicion: str | None = None
    accesorios: str | None = None
    imagenes: list[ImagenAnalisis] = field(default_factory=list)


@dataclass(frozen=True)
class Referencia:
    tipo: str
    titulo: str
    url: str
    fuente: str


@dataclass(frozen=True)
class ResultadoAnalisis:
    danio_sugerido: str
    procedimiento_sugerido: str
    confianza: float
    referencias: list[Referencia]  # sin uso desde la v1.3: el modelo ya no devuelve enlaces
    respuesta_json: dict[str, Any]
    modelo: str
    latencia_ms: int
    tokens_totales: int | None


class ErrorAnalisisIA(Exception):
    """Fallo de la llamada o respuesta fuera del esquema; el mensaje se muestra al tecnico."""


class DiagnosticoIAPuerto(Protocol):
    @property
    def modelo(self) -> str: ...

    async def analizar(self, solicitud: SolicitudAnalisis) -> ResultadoAnalisis: ...
