"""Logs estructurados JSON con request_id (RNF-17). Nunca se registran datos personales ni tokens."""

import contextvars
import json
import logging
import sys
from datetime import UTC, datetime

id_peticion: contextvars.ContextVar[str] = contextvars.ContextVar("id_peticion", default="-")


class FormatoJson(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        datos = {
            "momento": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "nivel": record.levelname,
            "modulo": record.name,
            "mensaje": record.getMessage(),
            "request_id": id_peticion.get(),
        }
        if record.exc_info:
            datos["excepcion"] = self.formatException(record.exc_info)
        return json.dumps(datos, ensure_ascii=False)


def configurar_logs() -> None:
    manejador = logging.StreamHandler(sys.stdout)
    manejador.setFormatter(FormatoJson())
    raiz = logging.getLogger()
    raiz.handlers = [manejador]
    raiz.setLevel(logging.INFO)
    logging.getLogger("uvicorn.access").handlers = [manejador]


def obtener_logger(nombre: str) -> logging.Logger:
    return logging.getLogger(nombre)
