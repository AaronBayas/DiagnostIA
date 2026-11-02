"""Errores de dominio tipados y su traduccion a HTTP (seccion 7.3, punto 6)."""

import re
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import DBAPIError


class ErrorDominio(Exception):
    estado_http = 400
    codigo_defecto = "ERROR"

    def __init__(
        self,
        mensaje: str,
        codigo: str | None = None,
        campo: str | None = None,
        confirmar: bool = False,
        extra: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(mensaje)
        self.extra = extra or {}
        self.mensaje = mensaje
        self.codigo = codigo or self.codigo_defecto
        self.campo = campo
        # Algunos rechazos deben persistir su rastro (intentos fallidos, avisos fallidos)
        self.confirmar_transaccion = confirmar


class ReglaNegocioError(ErrorDominio):
    estado_http = 409
    codigo_defecto = "REGLA_NEGOCIO"


class ValidacionError(ErrorDominio):
    estado_http = 422
    codigo_defecto = "VALIDACION"


class NoEncontradoError(ErrorDominio):
    estado_http = 404
    codigo_defecto = "NO_ENCONTRADO"


class NoAutenticadoError(ErrorDominio):
    estado_http = 401
    codigo_defecto = "NO_AUTENTICADO"


class PermisoError(ErrorDominio):
    estado_http = 403
    codigo_defecto = "SIN_PERMISO"


class DemasiadosIntentosError(ErrorDominio):
    estado_http = 429
    codigo_defecto = "BLOQUEADO"

    def __init__(
        self, mensaje: str, segundos_restantes: int, codigo: str | None = None, confirmar: bool = False
    ) -> None:
        super().__init__(
            mensaje, codigo, confirmar=confirmar, extra={"segundos_restantes": segundos_restantes}
        )
        self.segundos_restantes = segundos_restantes


# Traduccion de los errores DG0xx de los triggers (seccion 8.4)
MENSAJES_DG: dict[str, tuple[str, str]] = {
    "DG001": ("ESPECIALIDAD_SOLO_TECNICOS", "Solo un técnico puede tener especialidades."),
    "DG002": (
        "TECNICO_NO_VALIDO",
        "El técnico responsable debe estar activo y tener la especialidad del equipo.",
    ),
    "DG010": ("ESTADO_INICIAL_INVALIDO", "El primer estado de un ticket es Recibido."),
    "DG011": ("TRANSICION_NO_PERMITIDA", "Ese cambio de estado no está permitido."),
    "DG012": (
        "SIN_AUTORIZACION",
        "No se repara sin autorización: el cliente debe aceptar la orden de trabajo.",
    ),
    "DG013": ("CANCELACION_NO_PERMITIDA", "Un ticket se cancela solo cuando el cliente rechaza la orden."),
    "DG014": ("HISTORIAL_INMUTABLE", "El historial no se modifica."),
    "DG020": ("ORDEN_ESTADO_TICKET", "La orden de trabajo se crea solo en Diagnóstico o En reparación."),
    "DG021": ("ORDEN_BLOQUEADA", "Una versión enviada no se edita; crea una nueva versión."),
    "DG022": ("ORDEN_TRANSICION", "Ese cambio de estado de la orden no está permitido."),
    "DG023": ("ORDEN_ESTADO_TICKET", "La orden se envía solo en Diagnóstico o En reparación."),
    "DG024": ("ORDEN_SIN_LINEAS", "La orden necesita al menos una línea."),
    "DG025": ("SIN_DIAGNOSTICO_FINAL", "Registra el diagnóstico final antes de enviar la orden."),
    "DG026": ("ORDEN_BLOQUEADA", "Las líneas solo se editan en una orden en borrador."),
    "DG030": ("DANIO_INVALIDO", "El daño elegido no corresponde al tipo de equipo."),
}

_PATRON_DG = re.compile(r"DG0\d\d")


def traducir_error_bd(error: DBAPIError) -> ErrorDominio | None:
    coincidencia = _PATRON_DG.search(str(error.orig))
    if coincidencia and coincidencia.group(0) in MENSAJES_DG:
        codigo, mensaje = MENSAJES_DG[coincidencia.group(0)]
        return ReglaNegocioError(mensaje, codigo)
    return None


def _cuerpo(codigo: str, mensaje: str, campo: str | None = None, **extra: Any) -> dict[str, Any]:
    return {"error": {"codigo": codigo, "mensaje": mensaje, "campo": campo, **extra}}


def registrar_manejadores(app: FastAPI) -> None:
    @app.exception_handler(ErrorDominio)
    async def _dominio(_: Request, exc: ErrorDominio) -> JSONResponse:
        return JSONResponse(
            _cuerpo(exc.codigo, exc.mensaje, exc.campo, **exc.extra), status_code=exc.estado_http
        )

    @app.exception_handler(DBAPIError)
    async def _bd(_: Request, exc: DBAPIError) -> JSONResponse:
        traducido = traducir_error_bd(exc)
        if traducido is None:
            raise exc
        return JSONResponse(_cuerpo(traducido.codigo, traducido.mensaje), status_code=traducido.estado_http)

    @app.exception_handler(RequestValidationError)
    async def _validacion(_: Request, exc: RequestValidationError) -> JSONResponse:
        primero = exc.errors()[0] if exc.errors() else {}
        campo = ".".join(str(p) for p in primero.get("loc", [])[1:]) or None
        mensaje = str(primero.get("msg", "Revisa los datos enviados.")).removeprefix("Value error, ")
        return JSONResponse(_cuerpo("VALIDACION", mensaje, campo), status_code=422)
