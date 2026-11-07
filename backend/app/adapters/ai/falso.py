"""Adaptador falso para pruebas y E2E: respuesta determinista sin llamar a OpenAI."""

from typing import Any

from app.adapters.ai.puerto import ErrorAnalisisIA, Referencia, ResultadoAnalisis, SolicitudAnalisis
from app.adapters.ai.respuesta import interpretar_respuesta

PALABRA_FALLO = "forzar-fallo-ia"


def _paso(fase: str, titulo: str, detalle: str, herramientas: list[str], verificacion: str) -> dict[str, Any]:
    return {
        "fase": fase,
        "titulo": titulo,
        "detalle": detalle,
        "herramientas": herramientas,
        "precaucion": "",
        "verificacion": verificacion,
    }


class FalsoDiagnostico:
    @property
    def modelo(self) -> str:
        return "falso-diagnostico"

    async def analizar(self, solicitud: SolicitudAnalisis) -> ResultadoAnalisis:
        if PALABRA_FALLO in solicitud.sintomas:
            raise ErrorAnalisisIA("La IA tardó demasiado en responder. Intenta de nuevo.")
        equipo = solicitud.tipo_equipo.lower()
        datos: dict[str, Any] = {
            "diagnostico_general": f"Respuesta simulada para el {equipo} según el formulario y las fotos.",
            "danio_sugerido": f"Posible falla en el {equipo}: {solicitud.sintomas[:80]}",
            "coincidencia_con_reporte": "CONFIRMA" if solicitud.imagenes else "NO_CONCLUYENTE",
            "observaciones_imagenes": [
                {"foto": i.zona, "observacion": "Imagen recibida.", "relacion": "NO_CONCLUYENTE"}
                for i in solicitud.imagenes
            ],
            "causas_probables": [
                {"causa": "Falla de la pieza afectada", "probabilidad": "ALTA", "evidencia": "Síntomas"}
            ],
            "dificultad": "MEDIA",
            "herramientas": ["Multímetro", "Destornillador Phillips"],
            "repuestos_posibles": [],
            "advertencias": ["Desconecta la alimentación antes de abrir el equipo."],
            "pasos": [
                _paso(
                    "COMPROBACION", "Inspeccionar visualmente", "Revisa la zona afectada.", [], "Sin daños"
                ),
                _paso(
                    "COMPROBACION", "Medir voltajes", "Mide la entrada de energía.", ["Multímetro"], "19 V"
                ),
                _paso("REPARACION", "Reemplazar la pieza", "Cambia la pieza dañada.", [], "Encaja bien"),
                _paso("PRUEBA_FINAL", "Probar el equipo", "Enciende y prueba.", [], "Funciona"),
            ],
            "limitaciones": "Respuesta de prueba: no analiza las imágenes.",
            "confianza": 0.8 if solicitud.imagenes else 0.5,
        }
        danio, procedimiento, confianza, limpia = interpretar_respuesta(datos)
        return ResultadoAnalisis(danio, procedimiento, confianza, [], limpia, self.modelo, 5, 0)


__all__ = ["FalsoDiagnostico", "Referencia"]
