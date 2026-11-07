"""Adaptador de OpenAI: Responses API con Structured Outputs (json_schema estricto)."""

import json
import time
from typing import Any, cast

from openai import APIError, APITimeoutError, AsyncOpenAI

from app.adapters.ai.prompts import ESQUEMA_RESPUESTA, MENSAJE_SISTEMA, fabrica_prompt
from app.adapters.ai.puerto import ErrorAnalisisIA, ResultadoAnalisis, SolicitudAnalisis
from app.adapters.ai.respuesta import MENSAJE_FORMATO, interpretar_respuesta


class OpenAIDiagnostico:
    def __init__(self, clave: str, modelo: str, tiempo_maximo_s: int, razonamiento: str = "low") -> None:
        self._cliente = AsyncOpenAI(api_key=clave or "sin-clave", timeout=tiempo_maximo_s, max_retries=0)
        self._modelo = modelo
        self._razonamiento = razonamiento
        self._tiene_clave = bool(clave)

    @property
    def modelo(self) -> str:
        return self._modelo

    async def analizar(self, solicitud: SolicitudAnalisis) -> ResultadoAnalisis:
        if not self._tiene_clave:
            raise ErrorAnalisisIA("El servicio de IA no está configurado (falta OPENAI_API_KEY).")
        inicio = time.perf_counter()
        try:
            respuesta = await self._cliente.responses.create(
                model=self._modelo,
                instructions=MENSAJE_SISTEMA,
                input=cast(
                    Any,
                    [
                        {
                            "role": "user",
                            "content": fabrica_prompt(solicitud.tipo).contenido_usuario(solicitud),
                        }
                    ],
                ),
                text=cast(Any, {"format": {"type": "json_schema", **ESQUEMA_RESPUESTA}}),
                # Razonamiento bajo: respuesta en menos de OPENAI_TIMEOUT_S sin perder el analisis visual
                reasoning=cast(Any, {"effort": self._razonamiento}),
            )
        except APITimeoutError as error:
            raise ErrorAnalisisIA("La IA tardó demasiado en responder. Intenta de nuevo.") from error
        except APIError as error:
            raise ErrorAnalisisIA(f"El servicio de IA respondió con un error: {error.message}") from error
        latencia = int((time.perf_counter() - inicio) * 1000)
        try:
            datos = json.loads(respuesta.output_text)
        except (json.JSONDecodeError, TypeError) as error:
            raise ErrorAnalisisIA(MENSAJE_FORMATO) from error
        danio, procedimiento, confianza, limpia = interpretar_respuesta(datos)
        tokens = respuesta.usage.total_tokens if respuesta.usage else None
        return ResultadoAnalisis(danio, procedimiento, confianza, [], limpia, self._modelo, latencia, tokens)
