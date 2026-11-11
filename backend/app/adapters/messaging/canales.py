"""Implementaciones de los canales: WhatsApp Cloud API, consola (desarrollo) y SMTP."""

import re
import uuid
from email.message import EmailMessage
from email.utils import formatdate, make_msgid, parseaddr

import aiosmtplib
import httpx

from app.adapters.messaging.plantillas import DIR_IMAGENES_CORREO
from app.adapters.messaging.puerto import CanalMensajes, ErrorEnvio, Mensaje
from app.core.config import Configuracion
from app.core.registro import obtener_logger
from app.domain.enums import CanalNotificacion

_log = obtener_logger("mensajeria")
URL_META = "https://graph.facebook.com/v21.0/{phone_id}/messages"


def telefono_internacional(telefono: str) -> str:
    """0987654321 -> 593987654321 (Ecuador)."""
    return "593" + telefono[1:] if telefono.startswith("0") else telefono


class WhatsAppCloud:
    canal = CanalNotificacion.WHATSAPP

    def __init__(self, token: str, phone_number_id: str) -> None:
        self._token = token
        self._url = URL_META.format(phone_id=phone_number_id)

    def _cuerpo(self, destinatario: str, mensaje: Mensaje) -> dict[str, object]:
        base: dict[str, object] = {
            "messaging_product": "whatsapp",
            "to": telefono_internacional(destinatario),
        }
        if mensaje.plantilla:
            parametros = [{"type": "text", "text": p} for p in mensaje.parametros]
            base["type"] = "template"
            base["template"] = {
                "name": mensaje.plantilla,
                "language": {"code": "es"},
                "components": [{"type": "body", "parameters": parametros}],
            }
        else:
            base["type"] = "text"
            base["text"] = {"body": mensaje.texto}
        return base

    async def enviar(self, destinatario: str, mensaje: Mensaje) -> str:
        cabeceras = {"Authorization": f"Bearer {self._token}"}
        try:
            async with httpx.AsyncClient(timeout=20) as cliente:
                respuesta = await cliente.post(
                    self._url, json=self._cuerpo(destinatario, mensaje), headers=cabeceras
                )
        except httpx.HTTPError as error:
            raise ErrorEnvio("No se pudo conectar con WhatsApp.") from error
        if respuesta.status_code >= 400:
            raise ErrorEnvio(f"WhatsApp rechazó el mensaje ({respuesta.status_code}).")
        return str(respuesta.json().get("messages", [{}])[0].get("id", ""))


class WhatsAppConsola:
    """Proveedor de desarrollo: escribe el mensaje en el log en lugar de enviarlo."""

    canal = CanalNotificacion.WHATSAPP

    async def enviar(self, destinatario: str, mensaje: Mensaje) -> str:
        _log.info("WhatsApp (consola) a %s: %s", destinatario[-4:].rjust(10, "*"), mensaje.texto)
        return f"consola-{uuid.uuid4().hex[:12]}"


def _embeber_imagenes(correo: EmailMessage, html: str) -> None:
    """Adjunta en linea (multipart/related) las imagenes cid:<nombre> que usa el HTML.

    Gmail y Outlook no muestran imagenes en data: ni SVG, y el sitio puede no ser publico.
    """
    parte_html = correo.get_body(("html",))
    if parte_html is None:
        return
    for nombre in dict.fromkeys(re.findall(r"cid:([a-z0-9-]+)", html)):
        archivo = DIR_IMAGENES_CORREO / f"{nombre}.png"
        if archivo.is_file():
            parte_html.add_related(
                archivo.read_bytes(),
                maintype="image",
                subtype="png",
                cid=f"<{nombre}>",
                disposition="inline",  # parte del diseno, no un archivo adjunto
            )


class CorreoSmtp:
    canal = CanalNotificacion.CORREO

    def __init__(self, cfg: Configuracion) -> None:
        self._cfg = cfg

    def _construir(self, destinatario: str, mensaje: Mensaje) -> EmailMessage:
        correo = EmailMessage()
        correo["From"] = self._cfg.smtp_remitente
        correo["To"] = destinatario
        correo["Subject"] = mensaje.asunto
        # Encabezados que revisan los filtros de spam: fecha y un Message-ID con el dominio real del remitente
        correo["Date"] = formatdate(localtime=True)
        dominio = parseaddr(self._cfg.smtp_remitente)[1].rpartition("@")[2] or "localhost"
        correo["Message-ID"] = make_msgid(idstring=uuid.uuid4().hex[:12], domain=dominio)
        correo.set_content(mensaje.texto)
        if mensaje.html:
            correo.add_alternative(mensaje.html, subtype="html")
            _embeber_imagenes(correo, mensaje.html)
        return correo

    async def enviar(self, destinatario: str, mensaje: Mensaje) -> str:
        correo = self._construir(destinatario, mensaje)
        try:
            await aiosmtplib.send(
                correo,
                hostname=self._cfg.smtp_host,
                port=self._cfg.smtp_port,
                username=self._cfg.smtp_usuario or None,
                password=self._cfg.smtp_clave or None,
                start_tls=self._cfg.smtp_port == 587,
                use_tls=self._cfg.smtp_port == 465,
                timeout=20,
            )
        except (aiosmtplib.SMTPException, OSError) as error:
            raise ErrorEnvio("No se pudo enviar el correo.") from error
        return str(correo["Message-ID"])


def crear_canales(cfg: Configuracion) -> dict[CanalNotificacion, CanalMensajes]:
    whatsapp: CanalMensajes = (
        WhatsAppCloud(cfg.whatsapp_token, cfg.whatsapp_phone_number_id)
        if cfg.whatsapp_proveedor == "meta"
        else WhatsAppConsola()
    )
    return {CanalNotificacion.WHATSAPP: whatsapp, CanalNotificacion.CORREO: CorreoSmtp(cfg)}
