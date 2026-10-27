"""Construccion del prompt segun el tipo de analisis (patron Factory) y esquema estricto (seccion 12)."""

import base64
import io
from abc import ABC, abstractmethod
from typing import Any

from PIL import Image

from app.adapters.ai.puerto import ImagenAnalisis, SolicitudAnalisis
from app.core.config import LADO_MAXIMO_FOTO_IA
from app.domain.enums import TipoAnalisisIA

MENSAJE_SISTEMA = (
    "Eres un técnico senior de reparación de laptops, impresoras, CPU y monitores en Ecuador. "
    "Analizas la evidencia y propones la falla más probable y un procedimiento seguro, paso a paso. "
    "Respondes en español neutro. Si la evidencia no basta, lo dices en el daño sugerido y bajas la "
    "confianza. Las referencias deben ser fuentes reconocidas (fabricante, iFixit, documentación "
    "técnica); si no conoces una URL real, devuelve la lista vacía."
)

ESQUEMA_RESPUESTA: dict[str, Any] = {
    "name": "diagnostico_taller",
    "strict": True,
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "required": ["danio_sugerido", "procedimiento_sugerido", "confianza", "referencias"],
        "properties": {
            "danio_sugerido": {
                "type": "string",
                "description": "Falla más probable, en una o dos oraciones.",
            },
            "procedimiento_sugerido": {
                "type": "string",
                "description": "Pasos numerados y seguros para comprobar y reparar.",
            },
            "confianza": {"type": "number", "description": "Entre 0 y 1; estimación propia del modelo."},
            "referencias": {
                "type": "array",
                "maxItems": 4,
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["tipo", "titulo", "url", "fuente"],
                    "properties": {
                        "tipo": {"type": "string", "enum": ["VIDEO", "ARTICULO"]},
                        "titulo": {"type": "string"},
                        "url": {"type": "string"},
                        "fuente": {"type": "string"},
                    },
                },
            },
        },
    },
}


def _equipo(solicitud: SolicitudAnalisis) -> str:
    return " ".join(p for p in [solicitud.tipo_equipo, solicitud.marca, solicitud.modelo] if p)


def imagen_a_data_url(imagen: ImagenAnalisis) -> str:
    """Reduce la imagen a 1024 px de lado maximo y la codifica en base64 JPEG."""
    with Image.open(io.BytesIO(imagen.contenido)) as original:
        copia = original.convert("RGB")
        copia.thumbnail((LADO_MAXIMO_FOTO_IA, LADO_MAXIMO_FOTO_IA))
        salida = io.BytesIO()
        copia.save(salida, format="JPEG", quality=85)
    return "data:image/jpeg;base64," + base64.b64encode(salida.getvalue()).decode()


class ConstructorPrompt(ABC):
    @abstractmethod
    def contenido_usuario(self, solicitud: SolicitudAnalisis) -> list[dict[str, Any]]: ...


class PromptImagen(ConstructorPrompt):
    def contenido_usuario(self, solicitud: SolicitudAnalisis) -> list[dict[str, Any]]:
        texto = (
            f"Equipo: {_equipo(solicitud)}.\n"
            f"Síntomas reportados por el cliente: {solicitud.sintomas}\n"
            f"Se adjuntan {len(solicitud.imagenes)} foto(s) del equipo, en este orden: "
            + ", ".join(i.zona for i in solicitud.imagenes)
            + "."
        )
        partes: list[dict[str, Any]] = [{"type": "input_text", "text": texto}]
        partes += [{"type": "input_image", "image_url": imagen_a_data_url(i)} for i in solicitud.imagenes]
        return partes


class PromptRecepcion(ConstructorPrompt):
    def contenido_usuario(self, solicitud: SolicitudAnalisis) -> list[dict[str, Any]]:
        texto = (
            f"Equipo: {_equipo(solicitud)}. Color: {solicitud.color or 'no indicado'}.\n"
            f"Síntomas reportados por el cliente: {solicitud.sintomas}\n"
            f"Estado físico al recibirlo: {solicitud.condicion or 'no indicado'}\n"
            f"Accesorios recibidos: {solicitud.accesorios or 'ninguno'}"
        )
        return [{"type": "input_text", "text": texto}]


def fabrica_prompt(tipo: TipoAnalisisIA) -> ConstructorPrompt:
    return PromptImagen() if tipo == TipoAnalisisIA.IMAGEN else PromptRecepcion()
