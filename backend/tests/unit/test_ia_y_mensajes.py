import io
from decimal import Decimal

import pytest
from PIL import Image

from app.adapters.ai.prompts import ESQUEMA_RESPUESTA, PromptImagen, PromptRecepcion, fabrica_prompt
from app.adapters.ai.puerto import ErrorAnalisisIA, ImagenAnalisis, SolicitudAnalisis
from app.adapters.ai.respuesta import interpretar_respuesta
from app.adapters.messaging.plantillas import (
    ACENTO_PERSONAL,
    ContextoMensaje,
    construir_mensaje,
    mensaje_bienvenida_tecnico,
)
from app.adapters.storage.almacenamiento import detectar_tipo
from app.domain.enums import CanalNotificacion, TipoAnalisisIA, TipoNotificacionCliente
from app.schemas.paneles import LineaPublica
from app.services.mapeo import nivel_confianza
from app.services.publico import marcar_diferencias


def _jpeg(lado: int = 2000) -> bytes:
    salida = io.BytesIO()
    Image.new("RGB", (lado, lado // 2), (10, 20, 30)).save(salida, format="JPEG")
    return salida.getvalue()


def _solicitud(tipo: TipoAnalisisIA, imagenes: list[ImagenAnalisis] | None = None) -> SolicitudAnalisis:
    return SolicitudAnalisis(
        tipo=tipo,
        tipo_equipo="Laptop",
        marca="Lenovo",
        modelo="E14",
        color="Negro",
        sintomas="No enciende",
        condicion="Golpe en la tapa",
        accesorios="Cargador",
        imagenes=imagenes or [],
    )


class TestPrompt:
    def test_fabrica_elige_estrategia(self) -> None:
        assert isinstance(fabrica_prompt(TipoAnalisisIA.IMAGEN), PromptImagen)
        assert isinstance(fabrica_prompt(TipoAnalisisIA.RECEPCION), PromptRecepcion)

    def test_recepcion_incluye_estado_fisico_y_accesorios(self) -> None:
        partes = PromptRecepcion().contenido_usuario(_solicitud(TipoAnalisisIA.RECEPCION))
        assert len(partes) == 1
        texto = partes[0]["text"]
        assert "Golpe en la tapa" in texto and "Cargador" in texto and "Negro" in texto

    def test_imagen_adjunta_fotos_reducidas(self) -> None:
        imagenes = [ImagenAnalisis("Vista general", _jpeg(), "image/jpeg")]
        partes = PromptImagen().contenido_usuario(_solicitud(TipoAnalisisIA.IMAGEN, imagenes))
        assert partes[1]["type"] == "input_image"
        assert partes[1]["image_url"].startswith("data:image/jpeg;base64,")
        assert "Vista general" in partes[0]["text"]

    def test_esquema_estricto(self) -> None:
        assert ESQUEMA_RESPUESTA["strict"] is True
        assert ESQUEMA_RESPUESTA["schema"]["additionalProperties"] is False


class TestRespuesta:
    def test_limita_confianza_y_filtra_urls(self) -> None:
        datos = {
            "danio_sugerido": "Falla de fuente",
            "procedimiento_sugerido": "1. Medir",
            "confianza": 1.7,
            "referencias": [
                {"tipo": "VIDEO", "titulo": "a", "url": "ftp://malo", "fuente": "x"},
                {"tipo": "ARTICULO", "titulo": "b", "url": "https://ifixit.com", "fuente": "iFixit"},
            ],
        }
        _, _, confianza, referencias = interpretar_respuesta(datos)
        assert confianza == 1.0
        assert [r.url for r in referencias] == ["https://ifixit.com"]

    def test_formato_inesperado(self) -> None:
        with pytest.raises(ErrorAnalisisIA, match="formato esperado"):
            interpretar_respuesta({"danio_sugerido": "x"})

    @pytest.mark.parametrize(
        ("valor", "nivel"), [("0.75", "ALTA"), ("0.74", "MEDIA"), ("0.45", "MEDIA"), ("0.44", "BAJA")]
    )
    def test_niveles_de_confianza(self, valor: str, nivel: str) -> None:
        assert nivel_confianza(Decimal(valor)) == nivel


class TestPlantillas:
    def _contexto(self) -> ContextoMensaje:
        return ContextoMensaje(
            negocio="DiagnostIA",
            nombre="María",
            url_publica="https://taller.ec",
            direccion="Av. República 412",
            telefono_negocio="0987654321",
            tipo="laptop",
            marca="Lenovo",
            codigo="K7M2Q9",
            estado="Pruebas",
            frase_estado="Estamos haciendo las pruebas finales.",
            version=2,
            total="$140,00",
            costo_revision="$10,00",
            token="tok",
            fecha_expiracion="15 jun 2026 · 09:24",
            terminos="a) <b>Termino</b>",
        )

    def test_orden_servicio_whatsapp(self) -> None:
        m = construir_mensaje(
            TipoNotificacionCliente.ORDEN_SERVICIO, CanalNotificacion.WHATSAPP, self._contexto()
        )
        assert "K7M2Q9" in m.texto and "https://taller.ec/seguimiento?codigo=K7M2Q9" in m.texto
        assert m.plantilla == "orden_servicio" and m.html is None

    def test_orden_trabajo_menciona_costo_y_version(self) -> None:
        m = construir_mensaje(
            TipoNotificacionCliente.ORDEN_TRABAJO_ENVIADA, CanalNotificacion.CORREO, self._contexto()
        )
        assert "versión 2" in m.texto and "$140,00" in m.texto and "$10,00" in m.texto
        assert m.html and "Revisar orden de trabajo" in m.html

    def test_confirmacion_lleva_enlace_y_escapa_terminos(self) -> None:
        m = construir_mensaje(
            TipoNotificacionCliente.CONFIRMACION_INGRESO, CanalNotificacion.CORREO, self._contexto()
        )
        assert "https://taller.ec/confirmar-ingreso/tok" in m.texto
        assert m.html and "&lt;b&gt;Termino&lt;/b&gt;" in m.html

    def test_finalizacion_y_cambio_estado(self) -> None:
        c = self._contexto()
        assert (
            "Av. República 412"
            in construir_mensaje(
                TipoNotificacionCliente.AVISO_FINALIZACION, CanalNotificacion.WHATSAPP, c
            ).texto
        )
        assert (
            "pasó a: Pruebas"
            in construir_mensaje(TipoNotificacionCliente.CAMBIO_ESTADO, CanalNotificacion.WHATSAPP, c).texto
        )

    def test_bienvenida_tecnico_lleva_credenciales_y_enlace(self) -> None:
        c = self._contexto()
        c.codigo, c.usuario, c.contrasena = "", "abayasc", "Kx7mP2qR9tWz"
        m = mensaje_bienvenida_tecnico(c)
        assert "Usuario: abayasc" in m.texto and "Contraseña provisional: Kx7mP2qR9tWz" in m.texto
        assert "https://taller.ec/login" in m.texto
        assert m.texto.index("Contraseña provisional") < m.texto.index("\n--\n")
        assert m.html and "abayasc" in m.html and "Kx7mP2qR9tWz" in m.html
        assert "Ingresar a DiagnostIA" in m.html and ACENTO_PERSONAL in m.html


def test_firma_de_archivos() -> None:
    assert detectar_tipo(_jpeg(100)) == ("image/jpeg", "jpg")
    assert detectar_tipo(b"GIF89a....") is None


def test_diferencias_entre_versiones() -> None:
    def linea(d: str, c: str, p: str) -> LineaPublica:
        return LineaPublica(
            descripcion=d, cantidad=Decimal(c), precio_unitario=Decimal(p), importe=Decimal(c) * Decimal(p)
        )

    anteriores = [linea("Mano de obra", "1", "35"), linea("Pantalla", "1", "95"), linea("Limpieza", "1", "5")]
    actuales = [linea("Mano de obra", "1", "35"), linea("Pantalla", "1", "110"), linea("Bisagra", "1", "12")]
    resultado = {linea.descripcion: linea for linea in marcar_diferencias(actuales, anteriores)}
    assert resultado["Mano de obra"].cambio is None
    assert resultado["Pantalla"].cambio == "MODIFICADA" and resultado["Pantalla"].antes == "1 × $95,00"
    assert resultado["Bisagra"].cambio == "NUEVA"
    assert resultado["Limpieza"].cambio == "ELIMINADA"
