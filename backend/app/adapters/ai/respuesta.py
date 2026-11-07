"""Validacion y posproceso de la respuesta del modelo (seccion 12, Posproceso)."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, ValidationError

from app.adapters.ai.puerto import ErrorAnalisisIA

MENSAJE_FORMATO = "La respuesta de la IA no tuvo el formato esperado"
MAX_CAUSAS = 3
MAX_PASOS = 20
MAX_PROCEDIMIENTO = 12000

Fase = Literal["COMPROBACION", "REPARACION", "PRUEBA_FINAL"]
ORDEN_FASES: tuple[Fase, ...] = ("COMPROBACION", "REPARACION", "PRUEBA_FINAL")
NOMBRES_FASE: dict[Fase, str] = {
    "COMPROBACION": "Comprobación",
    "REPARACION": "Reparación",
    "PRUEBA_FINAL": "Prueba final",
}
NOMBRES_DIFICULTAD = {"BAJA": "Baja", "MEDIA": "Media", "ALTA": "Alta"}


class _Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class ObservacionImagen(_Modelo):
    foto: str
    observacion: str
    relacion: Literal["CONFIRMA", "CONTRADICE", "NO_CONCLUYENTE"]


class CausaProbable(_Modelo):
    causa: str
    probabilidad: Literal["ALTA", "MEDIA", "BAJA"]
    evidencia: str


class PasoReparacion(_Modelo):
    fase: Fase
    titulo: str
    detalle: str
    herramientas: list[str]
    precaucion: str
    verificacion: str


class RespuestaIA(_Modelo):
    diagnostico_general: str
    danio_sugerido: str
    coincidencia_con_reporte: Literal["CONFIRMA", "PARCIAL", "CONTRADICE", "NO_CONCLUYENTE"]
    observaciones_imagenes: list[ObservacionImagen]
    causas_probables: list[CausaProbable]
    dificultad: Literal["BAJA", "MEDIA", "ALTA"]
    herramientas: list[str]
    repuestos_posibles: list[str]
    advertencias: list[str]
    pasos: list[PasoReparacion]
    limitaciones: str
    confianza: float


def _lista(valores: list[str]) -> list[str]:
    return [v.strip() for v in valores if v and v.strip()]


def procedimiento_en_texto(r: RespuestaIA) -> str:
    """Texto numerado que se copia al diagnostico final al aprobar o ajustar la sugerencia."""
    lineas = [f"Dificultad: {NOMBRES_DIFICULTAD[r.dificultad]}"]
    if r.herramientas:
        lineas.append("Herramientas y materiales: " + ", ".join(r.herramientas))
    if r.repuestos_posibles:
        lineas.append("Repuestos posibles: " + ", ".join(r.repuestos_posibles))
    if r.advertencias:
        lineas += ["", "Advertencias de seguridad:"] + [f"- {a}" for a in r.advertencias]
    numero = 0
    for fase in ORDEN_FASES:
        pasos = [p for p in r.pasos if p.fase == fase]
        if not pasos:
            continue
        lineas += ["", NOMBRES_FASE[fase].upper()]
        for p in pasos:
            numero += 1
            lineas.append(f"{numero}. {p.titulo}")
            lineas.append(f"   {p.detalle}")
            if p.herramientas:
                lineas.append("   Herramientas: " + ", ".join(p.herramientas))
            if p.precaucion:
                lineas.append(f"   Precaución: {p.precaucion}")
            if p.verificacion:
                lineas.append(f"   Verificación: {p.verificacion}")
    return "\n".join(lineas)[:MAX_PROCEDIMIENTO].strip()


def interpretar_respuesta(datos: dict[str, Any]) -> tuple[str, str, float, dict[str, Any]]:
    """Valida contra el esquema y normaliza. Devuelve (danio, procedimiento, confianza, respuesta limpia)."""
    try:
        r = RespuestaIA.model_validate(datos)
    except ValidationError as error:
        raise ErrorAnalisisIA(MENSAJE_FORMATO) from error
    pasos = [p for p in r.pasos if p.titulo and p.detalle][:MAX_PASOS]
    if not r.danio_sugerido or not pasos:
        raise ErrorAnalisisIA(MENSAJE_FORMATO)
    # Las fases quedan en orden (comprobar, reparar, probar) aunque el modelo las mezcle
    pasos.sort(key=lambda p: ORDEN_FASES.index(p.fase))
    for p in pasos:
        p.herramientas = _lista(p.herramientas)
    r = r.model_copy(
        update={
            "pasos": pasos,
            "causas_probables": r.causas_probables[:MAX_CAUSAS],
            "herramientas": _lista(r.herramientas),
            "repuestos_posibles": _lista(r.repuestos_posibles),
            "advertencias": _lista(r.advertencias),
            "confianza": min(1.0, max(0.0, r.confianza)),
        }
    )
    return r.danio_sugerido, procedimiento_en_texto(r), r.confianza, r.model_dump()
