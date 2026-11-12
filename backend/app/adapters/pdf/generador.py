"""Generador de PDF de la orden de trabajo (WeasyPrint sobre plantilla HTML)."""

from pathlib import Path
from typing import Any, Protocol

from jinja2 import Environment, FileSystemLoader, select_autoescape

DIR_PLANTILLAS = Path(__file__).resolve().parents[2] / "templates"
_entorno = Environment(
    loader=FileSystemLoader(DIR_PLANTILLAS),
    autoescape=select_autoescape(["html"]),
)


class ErrorPDF(Exception):
    pass


class GeneradorPDF(Protocol):
    def generar(self, plantilla: str, contexto: dict[str, Any]) -> bytes: ...


class GeneradorWeasyPrint:
    def generar(self, plantilla: str, contexto: dict[str, Any]) -> bytes:
        html = _entorno.get_template(plantilla).render(**contexto)
        try:
            from weasyprint import HTML
        except (ImportError, OSError) as error:
            raise ErrorPDF("La generación de PDF no está disponible en este entorno.") from error
        # base_url: el logo y las olas del pie se cargan con rutas relativas a la carpeta de plantillas
        resultado: bytes = HTML(string=html, base_url=str(DIR_PLANTILLAS)).write_pdf()
        return resultado


def renderizar_html(plantilla: str, contexto: dict[str, Any]) -> str:
    return _entorno.get_template(plantilla).render(**contexto)
