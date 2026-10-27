"""Puerto de los canales de mensajeria (patron Strategy: WhatsApp o correo)."""

from dataclasses import dataclass, field
from typing import Protocol

from app.domain.enums import CanalNotificacion


@dataclass(frozen=True)
class Mensaje:
    asunto: str
    texto: str
    html: str | None = None
    plantilla: str | None = None
    parametros: list[str] = field(default_factory=list)


class ErrorEnvio(Exception):
    """El proveedor rechazo o no pudo entregar el mensaje."""


class CanalMensajes(Protocol):
    canal: CanalNotificacion

    async def enviar(self, destinatario: str, mensaje: Mensaje) -> str:
        """Envia el mensaje y devuelve el identificador del proveedor."""
        ...
