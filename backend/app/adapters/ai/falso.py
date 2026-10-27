"""Adaptador falso para pruebas y E2E: respuesta determinista sin llamar a OpenAI."""

from app.adapters.ai.puerto import ErrorAnalisisIA, Referencia, ResultadoAnalisis, SolicitudAnalisis
from app.adapters.ai.respuesta import interpretar_respuesta

PALABRA_FALLO = "forzar-fallo-ia"


class FalsoDiagnostico:
    @property
    def modelo(self) -> str:
        return "falso-diagnostico"

    async def analizar(self, solicitud: SolicitudAnalisis) -> ResultadoAnalisis:
        if PALABRA_FALLO in solicitud.sintomas:
            raise ErrorAnalisisIA("La IA tardó demasiado en responder. Intenta de nuevo.")
        datos = {
            "danio_sugerido": f"Posible falla en el {solicitud.tipo_equipo.lower()}: {solicitud.sintomas[:80]}",
            "procedimiento_sugerido": "1. Inspeccionar visualmente.\n2. Medir voltajes.\n3. Reemplazar la pieza.",
            "confianza": 0.8 if solicitud.imagenes else 0.5,
            "referencias": [
                {
                    "tipo": "ARTICULO",
                    "titulo": "Guías de reparación",
                    "url": "https://www.ifixit.com/Guide",
                    "fuente": "iFixit",
                },
            ],
        }
        danio, procedimiento, confianza, refs = interpretar_respuesta(datos)
        return ResultadoAnalisis(danio, procedimiento, confianza, refs, datos, self.modelo, 5, 0)


__all__ = ["FalsoDiagnostico", "Referencia"]
