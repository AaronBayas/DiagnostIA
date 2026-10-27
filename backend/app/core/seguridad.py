"""Contrasenas (argon2id), JWT y tokens aleatorios."""

import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Any

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.config import (
    ALFABETO_CONTRASENA_PROVISIONAL,
    BYTES_TOKEN_CONFIRMACION,
    LONGITUD_CONTRASENA_PROVISIONAL,
    LONGITUD_MINIMA_CONTRASENA,
    obtener_configuracion,
)
from app.core.reloj import ahora

_hasher = PasswordHasher()
ALGORITMO_JWT = "HS256"


def hashear_contrasena(contrasena: str) -> str:
    return _hasher.hash(contrasena)


def verificar_contrasena(contrasena: str, hash_guardado: str) -> bool:
    try:
        return _hasher.verify(hash_guardado, contrasena)
    except (VerifyMismatchError, InvalidHashError):
        return False


def contrasena_cumple_politica(contrasena: str) -> bool:
    return (
        len(contrasena) >= LONGITUD_MINIMA_CONTRASENA
        and any(c.isalpha() for c in contrasena)
        and any(c.isdigit() for c in contrasena)
    )


def generar_contrasena_provisional() -> str:
    """RN-02: 12 caracteres sin ambiguos, con al menos una letra y un numero."""
    while True:
        clave = "".join(
            secrets.choice(ALFABETO_CONTRASENA_PROVISIONAL) for _ in range(LONGITUD_CONTRASENA_PROVISIONAL)
        )
        if contrasena_cumple_politica(clave):
            return clave


def generar_token_confirmacion() -> str:
    return secrets.token_urlsafe(BYTES_TOKEN_CONFIRMACION)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def crear_jwt(datos: dict[str, Any], duracion: timedelta) -> str:
    momento = ahora()
    carga = {**datos, "iat": int(momento.timestamp()), "exp": momento + duracion}
    return jwt.encode(carga, obtener_configuracion().jwt_secreto, algorithm=ALGORITMO_JWT)


def leer_jwt(token: str, tipo: str) -> dict[str, Any] | None:
    try:
        carga: dict[str, Any] = jwt.decode(
            token, obtener_configuracion().jwt_secreto, algorithms=[ALGORITMO_JWT]
        )
    except jwt.PyJWTError:
        return None
    return carga if carga.get("tipo") == tipo else None


def sello_contrasena(fecha_cambio: datetime | None) -> int:
    """Marca que invalida las sesiones emitidas antes del ultimo cambio de contrasena."""
    return int(fecha_cambio.timestamp()) if fecha_cambio else 0
