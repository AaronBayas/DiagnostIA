"""Plantillas de mensajes al cliente y al personal (patron Template Method, seccion 10.7)."""

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, ClassVar

from jinja2 import Environment, FileSystemLoader, select_autoescape
from markupsafe import Markup

from app.adapters.messaging.puerto import Mensaje
from app.core.config import MAX_INTENTOS_LOGIN, MINUTOS_BLOQUEO_LOGIN
from app.domain.enums import CanalNotificacion, TipoNotificacionCliente

DIR_PLANTILLAS = Path(__file__).resolve().parents[2] / "templates"
# Imagenes del correo del cliente: el HTML las referencia como cid:<nombre> y el canal SMTP las embebe
DIR_IMAGENES_CORREO = DIR_PLANTILLAS / "correo_cliente"

_entorno = Environment(loader=FileSystemLoader(DIR_PLANTILLAS), autoescape=select_autoescape(["html"]))

Seccion = tuple[str, list[tuple[str, str]]]

# Color del boton del correo: violeta para el cliente y azul marino para el personal (seccion 11.2)
ACENTO_CLIENTE = "#6651A3"
ACENTO_PERSONAL = "#1F3A5F"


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
    acento: str = ACENTO_CLIENTE
    usuario: str = ""
    contrasena: str = ""
    momento: str = ""
    ip: str = ""
    navegador: str = ""

    @property
    def url_seguimiento(self) -> str:
        return f"{self.url_publica}/seguimiento?codigo={self.codigo}"

    @property
    def url_login(self) -> str:
        return f"{self.url_publica}/login"

    @property
    def url_confirmacion(self) -> str:
        return f"{self.url_publica}/confirmar-ingreso/{self.token}"

    @property
    def url_recuperar(self) -> str:
        return f"{self.url_publica}/recuperar-contrasena"

    @property
    def url_restablecer(self) -> str:
        """El token va en el fragmento (#): el navegador no lo envia al servidor ni queda en sus registros."""
        return f"{self.url_publica}/restablecer-contrasena#{self.token}"


class PlantillaMensaje(ABC):
    """Esqueleto comun: asunto, texto, boton opcional y HTML con el pie del negocio."""

    plantilla_whatsapp: str | None = None
    plantilla_html = "correo.html"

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

    def texto_correo(self, c: ContextoMensaje) -> str:
        """Texto plano del correo; por defecto el mismo que el de WhatsApp."""
        return self.texto(c)

    def construir(self, c: ContextoMensaje, canal: CanalNotificacion) -> Mensaje:
        if canal == CanalNotificacion.WHATSAPP:
            return Mensaje(self.asunto(c), self.texto(c), None, self.plantilla_whatsapp, self.parametros(c))
        # Los correos no llevan direccion, telefono ni horario de atencion del taller
        texto = self.texto_correo(c)
        html = _entorno.get_template(self.plantilla_html).render(**self.variables_html(c, texto))
        return Mensaje(self.asunto(c), f"{texto}\n\n--\n{c.negocio}", html)

    def terminos(self, c: ContextoMensaje) -> str | None:
        return None

    def variables_html(self, c: ContextoMensaje, texto: str) -> dict[str, Any]:
        return {
            "c": c,
            "asunto": self.asunto(c),
            "parrafos": texto.split("\n\n"),
            "boton": self.boton(c),
            "secciones": self.secciones(c),
            "terminos": self.terminos(c),
        }


ICONOS_SECCION = {
    "Tus datos": "usuario",
    "Tu equipo": "equipo",
    "Detalles de tu equipo": "equipo",
    "Lo que nos contaste": "alerta",
    "Fechas estimadas": "calendario",
}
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


class PlantillaCliente(PlantillaMensaje):
    """Correo al cliente con el diseno de DiagnostIA: cabecera, secciones en pildora y logo al pie.

    El texto plano y WhatsApp no cambian; el HTML usa su propio cuerpo, sin los enlaces escritos.
    """

    plantilla_html = "correo_cliente.html"
    titulo = ""
    subtitulo = "Tu equipo ha sido registrado correctamente en DiagnostIA."
    estilo: ClassVar[dict[str, bool]] = {}

    @abstractmethod
    def cuerpo_html(self, c: ContextoMensaje) -> list[str]: ...

    def nota(self, c: ContextoMensaje) -> str | None:
        return None

    def despedida(self, c: ContextoMensaje) -> str | None:
        return None

    def variables_html(self, c: ContextoMensaje, texto: str) -> dict[str, Any]:
        terminos = self.terminos(c)
        return {
            **self.estilo,
            "c": c,
            "asunto": self.asunto(c),
            "encabezado": (self.titulo, self.subtitulo),
            "parrafos": self.cuerpo_html(c),
            "boton": self.boton(c),
            "secciones": [(t, ICONOS_SECCION.get(t), filas) for t, filas in self.secciones(c)],
            "terminos": items_terminos(terminos) if terminos else [],
            "nota": self.nota(c),
            "despedida": self.despedida(c),
        }


class ConfirmacionIngreso(PlantillaCliente):
    titulo = "¡Confirmación de ingreso!"
    subtitulo = "Revisa los datos y acepta el ingreso de tu equipo."
    estilo: ClassVar[dict[str, bool]] = {
        "boton_icono": True,
        "boton_flecha": True,
        "dos_puntos": True,
        "valores_negrita": True,
    }

    # v1.8: el cliente acepta los terminos en el local y el correo es solo una copia, sin enlace (sin token)

    @staticmethod
    def _presencial(c: ContextoMensaje) -> bool:
        return not c.token

    def _copia(self, c: ContextoMensaje) -> str:
        return (
            f"Registramos el ingreso de tu equipo en {c.negocio}. Te enviamos una copia de los datos "
            "del formulario de ingreso y de los términos y condiciones que aceptaste en el local."
        )

    def variables_html(self, c: ContextoMensaje, texto: str) -> dict[str, Any]:
        variables = super().variables_html(c, texto)
        if self._presencial(c):
            variables["encabezado"] = ("¡Ingreso registrado!", "Esta es la copia de los datos de tu equipo.")
            variables["terminos_aviso"] = "Estos son los términos y condiciones que aceptaste en el local."
        return variables

    def cuerpo_html(self, c: ContextoMensaje) -> list[str]:
        if self._presencial(c):
            return [self._copia(c)]
        return [
            "Revisa los datos del ingreso de tu equipo y los términos y condiciones. "
            'Si todo está correcto, pulsa "Aceptar ingreso del equipo".',
            f"Este enlace vence el {c.fecha_expiracion}.",
        ]

    def asunto(self, c: ContextoMensaje) -> str:
        if self._presencial(c):
            return f"Datos del ingreso de tu equipo en {c.negocio}"
        return f"Confirma el ingreso de tu equipo en {c.negocio}"

    def texto(self, c: ContextoMensaje) -> str:
        if self._presencial(c):
            return f"Hola {c.nombre}.\n\n{self._copia(c)}"
        return (
            f"Hola {c.nombre}.\n\nRevisa los datos del ingreso de tu equipo y los términos y condiciones. "
            f'Si todo está correcto, pulsa "Aceptar ingreso del equipo": {c.url_confirmacion}\n\n'
            f"Este enlace vence el {c.fecha_expiracion}."
        )

    def boton(self, c: ContextoMensaje) -> tuple[str, str] | None:
        return None if self._presencial(c) else ("Aceptar ingreso del equipo", c.url_confirmacion)

    def terminos(self, c: ContextoMensaje) -> str | None:
        return c.terminos


class OrdenServicio(PlantillaCliente):
    plantilla_whatsapp = "ingreso_del_equipo"
    titulo = "¡Recibimos tu equipo!"
    estilo: ClassVar[dict[str, bool]] = {"mostrar_codigo": True}

    def cuerpo_html(self, c: ContextoMensaje) -> list[str]:
        # La frase es fija y format() escapa cada dato, asi que solo el <strong> llega como HTML
        frase = Markup(
            "{} recibió tu {} {}. Tu código de seguimiento es <strong>{}</strong>. Consulta el avance aquí:"
        )
        return [frase.format(c.negocio, c.tipo, c.marca, c.codigo)]

    def asunto(self, c: ContextoMensaje) -> str:
        return f"Recibimos tu equipo · código {c.codigo}"

    def texto(self, c: ContextoMensaje) -> str:
        """WhatsApp: sin enlace, remite al correo que se envia al mismo tiempo con el detalle."""
        return (
            f"Hola {c.nombre}. {c.negocio} recibió tu {c.tipo} {c.marca}. Tu código de seguimiento es "
            f"{c.codigo}. Te enviamos un correo electrónico con el detalle del ingreso; revísalo."
        )

    def texto_correo(self, c: ContextoMensaje) -> str:
        return (
            f"Hola {c.nombre}. {c.negocio} recibió tu {c.tipo} {c.marca}. Tu código de seguimiento es "
            f"{c.codigo}. Consulta el avance aquí: {c.url_seguimiento} (te pediremos los 4 últimos "
            "dígitos de este teléfono)."
        )

    def parametros(self, c: ContextoMensaje) -> list[str]:
        # Plantilla ingreso_del_equipo: {{1}} nombre, {{2}} negocio, {{3}} equipo, {{4}} codigo (sin enlace)
        return [c.nombre, c.negocio, f"{c.tipo} {c.marca}", c.codigo]


class CambioEstado(PlantillaMensaje):
    plantilla_whatsapp = "cambio_estado"

    def asunto(self, c: ContextoMensaje) -> str:
        return f"Tu {c.tipo} pasó a: {c.estado}"

    def texto(self, c: ContextoMensaje) -> str:
        return (
            f"Hola {c.nombre}. Tu {c.tipo} pasó a: {c.estado}. {c.frase_estado} Número de orden: {c.codigo}."
        )

    def parametros(self, c: ContextoMensaje) -> list[str]:
        """Plantilla de WhatsApp cambio_estado: {{1}} a {{5}}, sin enlace."""
        return [c.nombre, c.tipo, c.estado, c.frase_estado, c.codigo]


class OrdenTrabajoEnviada(PlantillaCliente):
    plantilla_whatsapp = "orden_trabajo_enviada"
    titulo = "¡Orden de trabajo creada!"
    subtitulo = "Revisa la orden de trabajo de la reparación de tu equipo."
    estilo: ClassVar[dict[str, bool]] = {
        "mostrar_codigo": True,
        "mayusculas": True,
        "separador": True,
        "terminos_con_letra": True,
    }

    def cuerpo_html(self, c: ContextoMensaje) -> list[str]:
        return [
            f"Te enviamos una orden de trabajo de tu {c.tipo} (versión {c.version}) por {c.total}. "
            f"Si la rechazas, se cobrará {c.costo_revision} por la revisión. "
            "Revísala y acéptala o recházala aquí:"
        ]

    def terminos(self, c: ContextoMensaje) -> str | None:
        return c.terminos or None

    def asunto(self, c: ContextoMensaje) -> str:
        return f"Te enviamos una orden de trabajo · código {c.codigo}"

    def texto(self, c: ContextoMensaje) -> str:
        """WhatsApp: sin enlace, remite al correo que se envia al mismo tiempo."""
        return (
            f"Hola {c.nombre}. Te enviamos la orden de trabajo de tu {c.tipo} (versión {c.version}) por "
            f"{c.total}. Revisa tu correo electrónico para aceptarla o rechazarla. Si la rechazas, se "
            f"cobrará {c.costo_revision} por la revisión."
        )

    def texto_correo(self, c: ContextoMensaje) -> str:
        return (
            f"Hola {c.nombre}. Te enviamos la orden de trabajo de tu {c.tipo} (versión {c.version}) por "
            f"{c.total}. Revísala y acéptala o recházala aquí: {c.url_seguimiento}. Si la rechazas, se "
            f"cobrará {c.costo_revision} por la revisión."
        )

    def boton(self, c: ContextoMensaje) -> tuple[str, str] | None:
        return ("Revisar orden de trabajo", c.url_seguimiento)

    def parametros(self, c: ContextoMensaje) -> list[str]:
        """Plantilla de WhatsApp orden_trabajo_enviada: {{1}} a {{5}}, sin enlace."""
        return [c.nombre, c.tipo, str(c.version), c.total, c.costo_revision]


class AvisoFinalizacion(PlantillaCliente):
    plantilla_whatsapp = "aviso_finalizacion"
    titulo = "¡Tu equipo está listo para retirar!"
    subtitulo = "La reparación de tu equipo terminó."
    estilo: ClassVar[dict[str, bool]] = {"boton_flecha": True, "dos_puntos": True, "valores_negrita": True}

    def cuerpo_html(self, c: ContextoMensaje) -> list[str]:
        return [
            "Tu equipo ya está listo para ser retirado. Puedes acercarte a nuestras instalaciones "
            "para recogerlo y continuar con su uso."
        ]

    def nota(self, c: ContextoMensaje) -> str | None:
        return (
            "Presenta tu código de seguimiento al retirar el equipo. "
            "Si tienes alguna duda, puedes contactarnos por nuestros canales de atención."
        )

    def despedida(self, c: ContextoMensaje) -> str | None:
        return f"¡Gracias por confiar en {c.negocio}!"

    def asunto(self, c: ContextoMensaje) -> str:
        return f"Tu equipo está listo para retirar · código {c.codigo}"

    def texto(self, c: ContextoMensaje) -> str:
        return (
            f"Hola {c.nombre}. La reparación de tu {c.tipo} terminó y ya está listo para retirar. "
            f"Número de orden: {c.codigo}. Te enviamos un correo electrónico con el detalle."
        )

    def texto_correo(self, c: ContextoMensaje) -> str:
        return f"Hola {c.nombre}. Tu {c.tipo} está listo para retirar. Código: {c.codigo}."

    def parametros(self, c: ContextoMensaje) -> list[str]:
        """Plantilla de WhatsApp aviso_finalizacion: {{1}} a {{3}}, sin direccion ni horario."""
        return [c.nombre, c.tipo, c.codigo]


PLANTILLAS: dict[TipoNotificacionCliente, PlantillaMensaje] = {
    TipoNotificacionCliente.CONFIRMACION_INGRESO: ConfirmacionIngreso(),
    TipoNotificacionCliente.ORDEN_SERVICIO: OrdenServicio(),
    TipoNotificacionCliente.CAMBIO_ESTADO: CambioEstado(),
    TipoNotificacionCliente.ORDEN_TRABAJO_ENVIADA: OrdenTrabajoEnviada(),
    TipoNotificacionCliente.AVISO_FINALIZACION: AvisoFinalizacion(),
}


class BienvenidaTecnico(PlantillaMensaje):
    """Correo al tecnico recien creado con su usuario y su contrasena provisional (RF-04)."""

    def asunto(self, c: ContextoMensaje) -> str:
        return f"Bienvenido a DiagnostIA · {c.negocio}"

    def texto(self, c: ContextoMensaje) -> str:
        return (
            f"Hola {c.nombre}. El administrador de {c.negocio} creó tu cuenta de técnico en DiagnostIA.\n\n"
            f"Ingresa en {c.url_login} con estas credenciales. Al entrar por primera vez deberás cambiar "
            "la contraseña provisional por una que solo tú conozcas.\n\n"
            "Si no esperabas este correo, avisa al administrador del taller."
        )

    def boton(self, c: ContextoMensaje) -> tuple[str, str] | None:
        return ("Ingresar a DiagnostIA", c.url_login)

    def secciones(self, c: ContextoMensaje) -> list[Seccion]:
        return [("Tus credenciales", [("Usuario", c.usuario), ("Contraseña provisional", c.contrasena)])]

    def construir(self, c: ContextoMensaje, canal: CanalNotificacion) -> Mensaje:
        """El HTML muestra las credenciales en una tabla; el texto plano las lleva en lineas propias."""
        mensaje = super().construir(c, canal)
        credenciales = f"Usuario: {c.usuario}\nContraseña provisional: {c.contrasena}"
        saludo, _, resto = mensaje.texto.partition("\n\n")
        return replace(mensaje, texto=f"{saludo}\n\n{credenciales}\n\n{resto}")


def mensaje_bienvenida_tecnico(c: ContextoMensaje) -> Mensaje:
    return mensaje_personal(BienvenidaTecnico(), c)


# ----- Seguridad de la cuenta del personal -----


def _detalle_acceso(titulo: str, c: ContextoMensaje) -> list[Seccion]:
    return [(titulo, [("Fecha", c.momento), ("Dirección IP", c.ip), ("Navegador", c.navegador)])]


class RecuperacionContrasena(PlantillaMensaje):
    """Enlace de un solo uso para crear una contrasena nueva."""

    def asunto(self, c: ContextoMensaje) -> str:
        return "Restablece tu contraseña de DiagnostIA"

    def texto(self, c: ContextoMensaje) -> str:
        return (
            f"Hola {c.nombre}. Recibimos una solicitud para restablecer la contraseña de tu cuenta "
            f"{c.usuario} en {c.negocio}.\n\nCrea una contraseña nueva aquí: {c.url_restablecer}\n\n"
            f"El enlace sirve una sola vez y vence el {c.fecha_expiracion}. Si no lo pediste, ignora este "
            "correo: tu contraseña no cambia."
        )

    def boton(self, c: ContextoMensaje) -> tuple[str, str] | None:
        return ("Crear una contraseña nueva", c.url_restablecer)

    def secciones(self, c: ContextoMensaje) -> list[Seccion]:
        return _detalle_acceso("Solicitud", c)


class NuevoInicioSesion(PlantillaMensaje):
    """Acceso desde un equipo o una red distinta a la del acceso anterior."""

    def asunto(self, c: ContextoMensaje) -> str:
        return "Nuevo inicio de sesión en tu cuenta de DiagnostIA"

    def texto(self, c: ContextoMensaje) -> str:
        return (
            f"Hola {c.nombre}. Alguien ingresó a tu cuenta {c.usuario} desde un equipo o una red distinta "
            "a la del último acceso.\n\nSi fuiste tú, no necesitas hacer nada. Si no reconoces este acceso, "
            f"crea una contraseña nueva de inmediato ({c.url_recuperar}) y avisa al administrador del taller."
        )

    def boton(self, c: ContextoMensaje) -> tuple[str, str] | None:
        return ("No fui yo: cambiar mi contraseña", c.url_recuperar)

    def secciones(self, c: ContextoMensaje) -> list[Seccion]:
        return _detalle_acceso("Detalle del acceso", c)


class CuentaBloqueada(PlantillaMensaje):
    """RN-03: la cuenta se bloquea tras los intentos fallidos seguidos."""

    def asunto(self, c: ContextoMensaje) -> str:
        return "Bloqueamos temporalmente tu cuenta de DiagnostIA"

    def texto(self, c: ContextoMensaje) -> str:
        return (
            f"Hola {c.nombre}. Hubo {MAX_INTENTOS_LOGIN} intentos seguidos de ingresar a tu cuenta "
            f"{c.usuario} con una contraseña incorrecta, así que bloqueamos el acceso por "
            f"{MINUTOS_BLOQUEO_LOGIN} minutos.\n\nSi fuiste tú, espera y vuelve a intentarlo, o crea una "
            f"contraseña nueva: {c.url_recuperar}\n\nSi no fuiste tú, alguien podría estar intentando "
            "entrar: crea una contraseña nueva y avisa al administrador del taller."
        )

    def boton(self, c: ContextoMensaje) -> tuple[str, str] | None:
        return ("Crear una contraseña nueva", c.url_recuperar)

    def secciones(self, c: ContextoMensaje) -> list[Seccion]:
        return _detalle_acceso("Último intento", c)


class ContrasenaCambiada(PlantillaMensaje):
    def asunto(self, c: ContextoMensaje) -> str:
        return "Tu contraseña de DiagnostIA cambió"

    def texto(self, c: ContextoMensaje) -> str:
        return (
            f"Hola {c.nombre}. La contraseña de tu cuenta {c.usuario} cambió y cerramos las sesiones "
            "abiertas en otros equipos.\n\nSi fuiste tú, no necesitas hacer nada. Si no fuiste tú, recupera "
            f"el acceso aquí ({c.url_recuperar}) y avisa al administrador del taller."
        )

    def boton(self, c: ContextoMensaje) -> tuple[str, str] | None:
        return ("No fui yo: recuperar mi cuenta", c.url_recuperar)

    def secciones(self, c: ContextoMensaje) -> list[Seccion]:
        return _detalle_acceso("Detalle del cambio", c)


def mensaje_personal(plantilla: PlantillaMensaje, c: ContextoMensaje) -> Mensaje:
    """Correos al personal: solo por correo y con el acento azul marino."""
    c.acento = ACENTO_PERSONAL
    return plantilla.construir(c, CanalNotificacion.CORREO)


def construir_mensaje(
    tipo: TipoNotificacionCliente, canal: CanalNotificacion, contexto: ContextoMensaje
) -> Mensaje:
    return PLANTILLAS[tipo].construir(contexto, canal)
