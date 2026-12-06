"""Tipos comunes de los DTO."""

import re
from collections.abc import Callable
from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, PlainSerializer

Dinero = Annotated[Decimal, PlainSerializer(lambda v: f"{v:.2f}", return_type=str, when_used="json")]
Cantidad = Annotated[
    Decimal, PlainSerializer(lambda v: f"{v.normalize():f}", return_type=str, when_used="json")
]


def _texto_limpio(valor: str) -> str:
    return re.sub(r"\s+", " ", valor).strip()


def _texto_opcional(valor: str | None) -> str | None:
    if valor is None:
        return None
    limpio = valor.strip()
    return limpio or None


TextoLimpio = Annotated[str, AfterValidator(_texto_limpio)]
TextoOpcional = Annotated[str | None, AfterValidator(_texto_opcional)]

# ----- Contenido de los campos (mismas reglas que frontend/src/lib/validaciones.ts) -----

LETRAS = "A-Za-zÁÉÍÓÚÜÑáéíóúüñ"
_SOLO_NOMBRE = re.compile(rf"[{LETRAS} .'&-]+")
_SOLO_COLOR = re.compile(rf"[{LETRAS} /-]+")
_SOLO_MARCA = re.compile(rf"[{LETRAS}0-9 .'&+-]+")
_SOLO_MODELO = re.compile(rf"[{LETRAS}0-9 .,/()+#_-]+")
_SOLO_SERIE = re.compile(r"[A-Za-z0-9 ./-]+")


def contar_letras(valor: str) -> int:
    return len(re.findall(rf"[{LETRAS}]", valor))


def _nombre(valor: str) -> str:
    if not _SOLO_NOMBRE.fullmatch(valor) or contar_letras(valor) < 2:
        raise ValueError("Usa solo letras en el nombre, sin números ni símbolos.")
    return valor


def _opcional(validar: Callable[[str], str]) -> Callable[[str | None], str | None]:
    return lambda valor: None if valor is None else validar(valor)


def _patron(patron: re.Pattern[str], mensaje: str, letras: int = 0) -> Callable[[str], str]:
    def validar(valor: str) -> str:
        if not patron.fullmatch(valor) or contar_letras(valor) < letras:
            raise ValueError(mensaje)
        return valor

    return validar


def _descripcion(letras: int) -> Callable[[str], str]:
    """Texto libre que debe describir algo: no basta con numeros o simbolos."""

    def validar(valor: str) -> str:
        if contar_letras(valor) < letras:
            raise ValueError("Describe con palabras; no escribas solo números o símbolos.")
        return valor

    return validar


_color = _patron(_SOLO_COLOR, "Escribe el color solo con letras.", 3)
_marca = _patron(_SOLO_MARCA, "Escribe la marca con letras y números, sin otros símbolos.", 1)
_modelo = _patron(_SOLO_MODELO, "El modelo admite letras, números, espacios y . , / ( ) + # _ -", 0)
_serie = _patron(_SOLO_SERIE, "El número de serie admite letras, números, espacios y . / -", 0)

NombrePersona = Annotated[str, AfterValidator(_texto_limpio), AfterValidator(_nombre)]
NombreOpcional = Annotated[str | None, AfterValidator(_texto_opcional), AfterValidator(_opcional(_nombre))]
ColorOpcional = Annotated[str | None, AfterValidator(_texto_opcional), AfterValidator(_opcional(_color))]
MarcaOpcional = Annotated[str | None, AfterValidator(_texto_opcional), AfterValidator(_opcional(_marca))]
ModeloOpcional = Annotated[str | None, AfterValidator(_texto_opcional), AfterValidator(_opcional(_modelo))]
SerieOpcional = Annotated[str | None, AfterValidator(_texto_opcional), AfterValidator(_opcional(_serie))]
Descripcion = Annotated[str, AfterValidator(_texto_limpio), AfterValidator(_descripcion(3))]
DescripcionCorta = Annotated[str, AfterValidator(_texto_limpio), AfterValidator(_descripcion(2))]
# Conserva los saltos de linea (pasos numerados del procedimiento)
DescripcionConLineas = Annotated[str, AfterValidator(_descripcion(3))]
DescripcionOpcional = Annotated[
    str | None, AfterValidator(_texto_opcional), AfterValidator(_opcional(_descripcion(2)))
]


def cedula_valida(numero: str) -> bool:
    """Cedula ecuatoriana: provincia 01-24 o 30, tercer digito menor a 6 y digito verificador modulo 10."""
    if not re.fullmatch(r"\d{10}", numero):
        return False
    provincia, tercero = int(numero[:2]), int(numero[2])
    if not (1 <= provincia <= 24 or provincia == 30) or tercero >= 6:
        return False
    suma = 0
    for i, digito in enumerate(numero[:9]):
        producto = int(digito) * (2 if i % 2 == 0 else 1)
        suma += producto - 9 if producto > 9 else producto
    return (10 - suma % 10) % 10 == int(numero[9])


def ruc_valido(numero: str) -> bool:
    """RUC: persona natural (cedula + establecimiento), entidad publica (6) o sociedad privada (9).

    Para sociedades solo se revisa la estructura: el SRI emite RUC nuevos que no cumplen el modulo 11.
    """
    if not re.fullmatch(r"\d{13}", numero):
        return False
    provincia, tercero = int(numero[:2]), int(numero[2])
    if not (1 <= provincia <= 24 or provincia == 30):
        return False
    if tercero < 6:
        return cedula_valida(numero[:10]) and numero[10:] != "000"
    if tercero == 6:
        return numero[9:] != "0000"
    return tercero == 9 and numero[10:] != "000"


def identificacion_valida(numero: str) -> bool:
    return cedula_valida(numero) if len(numero) == 10 else ruc_valido(numero)


class Dto(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class Ok(Dto):
    ok: bool = True


class UsuarioResumen(Dto):
    id: int
    nombre: str
    foto_url: str | None


class Pagina[T](Dto):
    elementos: list[T]
    total: int
    pagina: int
    tamano: int


class TipoSalida(Dto):
    id: int
    nombre: str


class MarcaSalida(Dto):
    id: int
    nombre: str


class DanioCatalogoSalida(Dto):
    id: int
    nombre: str


class EventoSalida(Dto):
    tipo: str
    descripcion: str
    autor: str | None
    fecha: datetime
