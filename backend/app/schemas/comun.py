"""Tipos comunes de los DTO."""

import re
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
