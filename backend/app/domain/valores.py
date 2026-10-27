"""Objetos de valor y reglas puras: usuario, codigo, dinero y fechas estimadas."""

import re
import secrets
import unicodedata
from collections.abc import Iterable
from datetime import date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal

from app.core.config import ALFABETO_CODIGO, DIAS_HABILES_ESTIMADOS, HORA_ESTIMADA, LONGITUD_CODIGO
from app.core.reloj import ZONA_LOCAL

CENTAVO = Decimal("0.01")


def _sin_tildes(texto: str) -> str:
    normal = unicodedata.normalize("NFKD", texto.lower().replace("ñ", "n"))
    return "".join(c for c in normal if c.isascii() and c.isalnum())


def usuario_base(nombres: str, primer_apellido: str, segundo_apellido: str | None) -> str:
    """RN-01: inicial del nombre + primer apellido + inicial del segundo apellido."""
    inicial = _sin_tildes(nombres)[:1]
    apellido = _sin_tildes(primer_apellido)
    segunda = _sin_tildes(segundo_apellido or "")[:1]
    return f"{inicial}{apellido}{segunda}"[:47]


def usuario_disponible(base: str, existentes: Iterable[str]) -> str:
    """Si la base existe se agrega 2, 3... (abayasc, abayasc2...)."""
    ocupados = set(existentes)
    if base not in ocupados:
        return base
    numero = 2
    while f"{base}{numero}" in ocupados:
        numero += 1
    return f"{base}{numero}"


def generar_codigo_seguimiento() -> str:
    """RN-07: 6 caracteres sin 0, O, 1 ni I."""
    return "".join(secrets.choice(ALFABETO_CODIGO) for _ in range(LONGITUD_CODIGO))


def total_linea(cantidad: Decimal, precio: Decimal) -> Decimal:
    return (cantidad * precio).quantize(CENTAVO, rounding=ROUND_HALF_UP)


def total_orden(lineas: Iterable[tuple[Decimal, Decimal]]) -> Decimal:
    """RN-16: suma de lineas redondeadas a centavos; sin IVA."""
    return sum((total_linea(c, p) for c, p in lineas), Decimal("0.00")).quantize(CENTAVO)


def formatear_dinero(valor: Decimal) -> str:
    """RNF-18: $1.234,50."""
    entero, decimales = f"{valor.quantize(CENTAVO):,.2f}".split(".")
    return f"${entero.replace(',', '.')},{decimales}"


_PATRON_PRECIO = re.compile(r"^\d+([.,]\d{1,2})?$")


def leer_precio(texto: str) -> Decimal | None:
    """Acepta '10', '10,50' o '10.50'."""
    limpio = texto.strip()
    if not _PATRON_PRECIO.match(limpio):
        return None
    return Decimal(limpio.replace(",", "."))


def sumar_dias_habiles(inicio: date, dias: int) -> date:
    actual = inicio
    restantes = dias
    while restantes > 0:
        actual += timedelta(days=1)
        if actual.weekday() < 5:
            restantes -= 1
    return actual


def calcular_fechas_estimadas(recepcion: datetime) -> dict[str, datetime]:
    """RN-22: dias habiles desde la recepcion, a las 17:00 hora local."""
    dia_local = recepcion.astimezone(ZONA_LOCAL).date()
    return {
        estado: datetime.combine(sumar_dias_habiles(dia_local, dias), time(HORA_ESTIMADA), ZONA_LOCAL)
        for estado, dias in DIAS_HABILES_ESTIMADOS.items()
    }


def enmascarar_serial(serial: str | None) -> str | None:
    if not serial:
        return None
    return "••••" + serial[-4:]


def enmascarar_telefono(telefono: str) -> str:
    return "•••• ••" + telefono[-4:]


def enmascarar_correo(correo: str) -> str:
    usuario, _, dominio = correo.partition("@")
    return f"{usuario[:2]}•••@{dominio}"


def enmascarar_ip(ip: str | None) -> str | None:
    if not ip:
        return None
    partes = ip.split(".")
    return ".".join([*partes[:2], "x", "x"]) if len(partes) == 4 else ip.split(":")[0] + ":…"
