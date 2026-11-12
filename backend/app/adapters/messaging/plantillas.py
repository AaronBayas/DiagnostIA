"""Plantillas de mensajes al cliente (patron Template Method, seccion 10.7)."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
import re

from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.adapters.messaging.puerto import Mensaje
from app.core.config import HORARIO_ATENCION
from app.domain.enums import CanalNotificacion, TipoNotificacionCliente

_entorno = Environment(
    loader=FileSystemLoader(Path(__file__).resolve().parents[2] / "templates"),
    autoescape=select_autoescape(["html"]),
)

_ITEM_TERMINOS = re.compile(r"^([a-zA-Z0-9]{1,2})[).]\s+(.*)$")


def items_terminos(texto: str) -> list[tuple[str, str]]:
    """'a) Texto' por linea -> [('a', 'Texto')]; una linea sin letra continua el item anterior.

    Las lineas antes del primer item (el titulo del documento) se omiten: la seccion ya lo muestra.
    """
    items: list[tuple[str, str]] = []
    sueltas: list[str] = []
    for linea in (lin.strip() for lin in texto.splitlines()):
        if not linea:
            continue
        coincide = _ITEM_TERMINOS.match(linea)
        if coincide:
            items.append((coincide[1], coincide[2]))
        elif items:
            items[-1] = (items[-1][0], f"{items[-1][1]} {linea}")
        else:
            sueltas.append(linea)
    return items or [(chr(97 + i), t) for i, t in enumerate(sueltas)]


Seccion = tuple[str, list[tuple[str, str]]]


@dataclass
class ContextoMensaje:
    negocio: str
    nombre: str
    url_publica: str
    direccion: str = ""
    telefono_negocio: str = ""
    tipo: str = ""
    marca: str = ""
    codigo: str = ""
    estado: str = ""
    frase_estado: str = ""
    version: int = 0
    total: str = ""
    costo_revision: str = ""
    token: str = ""
    fecha_expiracion: str = ""
    terminos: str = ""
    secciones: list[Seccion] = field(default_factory=list)

    @property
    def url_seguimiento(self) -> str:
        return f"{self.url_publica}/seguimiento?codigo={self.codigo}"

    @property
    def url_confirmacion(self) -> str:
        return f"{self.url_publica}/confirmar-ingreso/{self.token}"


class PlantillaMensaje(ABC):
    """Esqueleto comun: asunto, texto, boton opcional y HTML con el pie del negocio."""

    plantilla_whatsapp: str | None = None

    @abstractmethod
    def asunto(self, c: ContextoMensaje) -> str: ...

    @abstractmethod
    def texto(self, c: ContextoMensaje) -> str: ...

    def parametros(self, c: ContextoMensaje) -> list[str]:
        return [c.nombre]

    def boton(self, c: ContextoMensaje) -> tuple[str, str] | None:
        return ("Ver el estado de mi reparación", c.url_seguimiento) if c.codigo else None

    def secciones(self, c: ContextoMensaje) -> list[Seccion]:
        return c.secciones

    def construir(self, c: ContextoMensaje, canal: CanalNotificacion) -> Mensaje:
        texto = self.texto(c)
        if canal == CanalNotificacion.WHATSAPP:
            return Mensaje(self.asunto(c), texto, None, self.plantilla_whatsapp, self.parametros(c))
        html = _entorno.get_template("correo.html").render(
            c=c,
            asunto=self.asunto(c),
            parrafos=texto.split("\n\n"),
            boton=self.boton(c),
            secciones=self.secciones(c),
            terminos=self.terminos(c),
        )
        return Mensaje(
            self.asunto(c), f"{texto}\n\n--\n{c.negocio} · {c.direccion} · {c.telefono_negocio}", html
        )

    def terminos(self, c: ContextoMensaje) -> str | None:
        return None


class ConfirmacionIngreso(PlantillaMensaje):
    def asunto(self, c: ContextoMensaje) -> str:
        return f"Confirma el ingreso de tu equipo en {c.negocio}"

    def texto(self, c: ContextoMensaje) -> str:
        return (
            f"Hola {c.nombre}.\n\nRevisa los datos del ingreso de tu equipo y los términos y condiciones. "
            f'Si todo está correcto, pulsa "Aceptar ingreso del equipo": {c.url_confirmacion}\n\n'
            f"Este enlace vence el {c.fecha_expiracion}."
        )

    def boton(self, c: ContextoMensaje) -> tuple[str, str] | None:
        return ("Aceptar ingreso del equipo", c.url_confirmacion)

    def terminos(self, c: ContextoMensaje) -> str | None:
        return c.terminos


class OrdenServicio(PlantillaMensaje):
    plantilla_whatsapp = "orden_servicio"

    def asunto(self, c: ContextoMensaje) -> str:
        return f"Recibimos tu equipo · código {c.codigo}"

    def texto(self, c: ContextoMensaje) -> str:
        return (
            f"Hola {c.nombre}. {c.negocio} recibió tu {c.tipo} {c.marca}. Tu código de seguimiento es "
            f"{c.codigo}. Consulta el avance aquí: {c.url_seguimiento} (te pediremos los 4 últimos "
            "dígitos de este teléfono)."
        )

    def parametros(self, c: ContextoMensaje) -> list[str]:
        return [c.nombre, c.negocio, f"{c.tipo} {c.marca}", c.codigo, c.url_seguimiento]


class CambioEstado(PlantillaMensaje):
    plantilla_whatsapp = "cambio_estado"

    def asunto(self, c: ContextoMensaje) -> str:
        return f"Tu {c.tipo} pasó a: {c.estado}"

    def texto(self, c: ContextoMensaje) -> str:
        return (
            f"Hola {c.nombre}. Tu {c.tipo} pasó a: {c.estado}. {c.frase_estado} Detalle: {c.url_seguimiento}"
        )

    def parametros(self, c: ContextoMensaje) -> list[str]:
        return [c.nombre, c.tipo, c.estado, c.frase_estado, c.url_seguimiento]


class OrdenTrabajoEnviada(PlantillaMensaje):
    plantilla_whatsapp = "orden_trabajo_enviada"

    def asunto(self, c: ContextoMensaje) -> str:
        return f"Te enviamos una orden de trabajo · código {c.codigo}"

    def texto(self, c: ContextoMensaje) -> str:
        return (
            f"Hola {c.nombre}. Te enviamos la orden de trabajo de tu {c.tipo} (versión {c.version}) por "
            f"{c.total}. Revísala y acéptala o recházala aquí: {c.url_seguimiento}. Si la rechazas, se "
            f"cobrará {c.costo_revision} por la revisión."
        )

    def boton(self, c: ContextoMensaje) -> tuple[str, str] | None:
        return ("Revisar orden de trabajo", c.url_seguimiento)

    def parametros(self, c: ContextoMensaje) -> list[str]:
        return [c.nombre, c.tipo, str(c.version), c.total, c.url_seguimiento, c.costo_revision]


class AvisoFinalizacion(PlantillaMensaje):
    plantilla_whatsapp = "aviso_finalizacion"

    def asunto(self, c: ContextoMensaje) -> str:
        return f"Tu equipo está listo para retirar · código {c.codigo}"

    def texto(self, c: ContextoMensaje) -> str:
        return (
            f"Hola {c.nombre}. Tu {c.tipo} está listo para retirar en {c.direccion}, "
            f"{HORARIO_ATENCION}. Código: {c.codigo}."
        )

    def parametros(self, c: ContextoMensaje) -> list[str]:
        return [c.nombre, c.tipo, c.direccion, c.codigo]


PLANTILLAS: dict[TipoNotificacionCliente, PlantillaMensaje] = {
    TipoNotificacionCliente.CONFIRMACION_INGRESO: ConfirmacionIngreso(),
    TipoNotificacionCliente.ORDEN_SERVICIO: OrdenServicio(),
    TipoNotificacionCliente.CAMBIO_ESTADO: CambioEstado(),
    TipoNotificacionCliente.ORDEN_TRABAJO_ENVIADA: OrdenTrabajoEnviada(),
    TipoNotificacionCliente.AVISO_FINALIZACION: AvisoFinalizacion(),
}


def construir_mensaje(
    tipo: TipoNotificacionCliente, canal: CanalNotificacion, contexto: ContextoMensaje
) -> Mensaje:
    return PLANTILLAS[tipo].construir(contexto, canal)
