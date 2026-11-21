import base64
import io
from decimal import Decimal
from typing import Any

import pytest
from PIL import Image

from app.adapters.ai.prompts import (
    ESQUEMA_RESPUESTA,
    PromptImagen,
    PromptRecepcion,
    fabrica_prompt,
    imagen_a_data_url,
)
from app.adapters.ai.puerto import ErrorAnalisisIA, ImagenAnalisis, SolicitudAnalisis
from app.adapters.ai.respuesta import interpretar_respuesta
from app.adapters.messaging.canales import CorreoSmtp
from app.adapters.messaging.plantillas import (
    ACENTO_PERSONAL,
    ContextoMensaje,
    construir_mensaje,
    items_terminos,
    mensaje_bienvenida_tecnico,
)
from app.adapters.storage.almacenamiento import detectar_tipo
from app.core.config import HORARIO_ATENCION, LADO_MAXIMO_FOTO_IA, Configuracion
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
        danio_reportado="Daño por líquido",
        condicion="Golpe en la tapa",
        accesorios="Cargador",
        imagenes=imagenes or [],
    )


def _paso(fase: str, titulo: str = "Desconectar la batería") -> dict[str, Any]:
    return {
        "fase": fase,
        "titulo": titulo,
        "detalle": "Retira los tornillos de la tapa inferior.",
        "herramientas": ["Destornillador Phillips #0", " "],
        "precaucion": "No hagas palanca cerca de la batería.",
        "verificacion": "",
    }


def _respuesta(**cambios: Any) -> dict[str, Any]:
    datos: dict[str, Any] = {
        "diagnostico_general": "Probable daño por líquido en la placa.",
        "danio_sugerido": "Daño por líquido en la placa base",
        "coincidencia_con_reporte": "CONFIRMA",
        "observaciones_imagenes": [
            {"foto": "Vista general", "observacion": "Manchas secas", "relacion": "CONFIRMA"}
        ],
        "causas_probables": [
            {"causa": f"Causa {n}", "probabilidad": "MEDIA", "evidencia": "Síntomas"} for n in range(5)
        ],
        "dificultad": "MEDIA",
        "herramientas": ["Multímetro"],
        "repuestos_posibles": [],
        "advertencias": ["Desconecta la batería."],
        "pasos": [_paso("PRUEBA_FINAL", "Probar"), _paso("COMPROBACION"), _paso("REPARACION", "Limpiar")],
        "limitaciones": "Hay que abrir el equipo.",
        "confianza": 1.7,
    }
    return {**datos, **cambios}


class TestPrompt:
    def test_fabrica_elige_estrategia(self) -> None:
        assert isinstance(fabrica_prompt(TipoAnalisisIA.IMAGEN), PromptImagen)
        assert isinstance(fabrica_prompt(TipoAnalisisIA.RECEPCION), PromptRecepcion)

    def test_recepcion_envia_el_formulario_completo(self) -> None:
        partes = PromptRecepcion().contenido_usuario(_solicitud(TipoAnalisisIA.RECEPCION))
        assert len(partes) == 1
        texto = partes[0]["text"]
        for dato in ("Daño por líquido", "No enciende", "Golpe en la tapa", "Cargador", "Negro"):
            assert dato in texto

    def test_imagen_envia_formulario_y_fotos_en_alto_detalle(self) -> None:
        imagenes = [
            ImagenAnalisis(zona, _jpeg(), "image/jpeg")
            for zona in ("Vista general", "Zona afectada", "Otra zona afectada")
        ]
        partes = PromptImagen().contenido_usuario(_solicitud(TipoAnalisisIA.IMAGEN, imagenes))
        texto = partes[0]["text"]
        assert (
            "<formulario_recepcion>" in texto and "Daño por líquido" in texto and "Golpe en la tapa" in texto
        )
        assert "1. Vista general\n2. Zona afectada\n3. Otra zona afectada" in texto
        assert [p["type"] for p in partes[1:]] == ["input_image"] * 3
        assert all(
            p["detail"] == "high" and p["image_url"].startswith("data:image/jpeg;base64,") for p in partes[1:]
        )

    def test_reduce_la_foto_antes_de_enviarla(self) -> None:
        url = imagen_a_data_url(ImagenAnalisis("Vista general", _jpeg(4000), "image/jpeg"))
        with Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))) as enviada:
            assert max(enviada.size) == LADO_MAXIMO_FOTO_IA

    def test_esquema_estricto_y_sin_enlaces(self) -> None:
        def revisar(nodo: dict[str, Any]) -> None:
            if nodo.get("type") == "object":
                assert nodo["additionalProperties"] is False
                assert set(nodo["required"]) == set(nodo["properties"])
                for hijo in nodo["properties"].values():
                    revisar(hijo)
            if nodo.get("type") == "array":
                revisar(nodo["items"])

        assert ESQUEMA_RESPUESTA["strict"] is True
        revisar(ESQUEMA_RESPUESTA["schema"])
        assert "referencias" not in ESQUEMA_RESPUESTA["schema"]["properties"]


class TestRespuesta:
    def test_normaliza_confianza_causas_y_orden_de_fases(self) -> None:
        danio, _, confianza, limpia = interpretar_respuesta(_respuesta())
        assert danio == "Daño por líquido en la placa base" and confianza == 1.0
        assert len(limpia["causas_probables"]) == 3
        assert [p["fase"] for p in limpia["pasos"]] == ["COMPROBACION", "REPARACION", "PRUEBA_FINAL"]
        assert limpia["pasos"][0]["herramientas"] == ["Destornillador Phillips #0"]

    def test_procedimiento_en_texto_para_el_diagnostico_final(self) -> None:
        _, procedimiento, _, _ = interpretar_respuesta(_respuesta())
        lineas = procedimiento.splitlines()
        # Solo el resumen de los pasos, numerado y en orden de fases
        assert len(lineas) == 3
        assert lineas[0].startswith("1. Desconectar la batería: ")
        assert lineas[1].startswith("2. Limpiar") and lineas[2].startswith("3. Probar")
        sobrantes = ("Dificultad", "Herramientas", "Repuestos", "Advertencias", "Precaución", "Verificación")
        assert not [s for s in sobrantes if s in procedimiento]

    def test_sin_pasos_es_formato_inesperado(self) -> None:
        with pytest.raises(ErrorAnalisisIA, match="formato esperado"):
            interpretar_respuesta(_respuesta(pasos=[]))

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
        assert "K7M2Q9" in m.texto and "correo electrónico" in m.texto and "https://" not in m.texto
        assert m.plantilla == "ingreso_del_equipo" and m.html is None
        assert m.parametros == ["María", "DiagnostIA", "laptop Lenovo", "K7M2Q9"]

    def test_variables_de_whatsapp_coinciden_con_las_plantillas_de_meta(self) -> None:
        c = self._contexto()

        def whatsapp(tipo: TipoNotificacionCliente) -> list[str]:
            return construir_mensaje(tipo, CanalNotificacion.WHATSAPP, c).parametros

        assert whatsapp(TipoNotificacionCliente.CAMBIO_ESTADO) == [
            "María", "laptop", "Pruebas", "Estamos haciendo las pruebas finales.", "K7M2Q9"
        ]  # fmt: skip
        assert whatsapp(TipoNotificacionCliente.ORDEN_TRABAJO_ENVIADA) == [
            "María", "laptop", "2", "$140,00", "$10,00"
        ]  # fmt: skip
        assert whatsapp(TipoNotificacionCliente.AVISO_FINALIZACION) == ["María", "laptop", "K7M2Q9"]
        for tipo in TipoNotificacionCliente:
            if tipo != TipoNotificacionCliente.CONFIRMACION_INGRESO:  # solo por correo
                assert all(p and "https://" not in p for p in whatsapp(tipo))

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

    def test_copia_del_ingreso_presencial_sin_boton_y_con_terminos_aceptados_en_el_local(self) -> None:
        c = self._contexto()
        c.token, c.fecha_expiracion = "", ""
        m = construir_mensaje(TipoNotificacionCliente.CONFIRMACION_INGRESO, CanalNotificacion.CORREO, c)
        assert m.html and "Aceptar ingreso del equipo" not in m.html and "confirmar-ingreso" not in m.html
        assert "/confirmar-ingreso" not in m.texto and "vence" not in m.texto
        assert (
            "Registramos el ingreso de tu equipo" in m.html
            and "Registramos el ingreso de tu equipo" in m.texto
        )
        assert "Estos son los términos y condiciones que aceptaste en el local" in m.html
        assert "&lt;b&gt;Termino&lt;/b&gt;" in m.html
        assert m.asunto == "Datos del ingreso de tu equipo en DiagnostIA"

    def test_finalizacion_y_cambio_estado(self) -> None:
        c = self._contexto()
        listo = construir_mensaje(TipoNotificacionCliente.AVISO_FINALIZACION, CanalNotificacion.WHATSAPP, c)
        assert "listo para retirar" in listo.texto and "Av. República 412" not in listo.texto
        assert (
            "pasó a: Pruebas"
            in construir_mensaje(TipoNotificacionCliente.CAMBIO_ESTADO, CanalNotificacion.WHATSAPP, c).texto
        )

    def test_correo_cliente_embebe_solo_el_logo(self) -> None:
        c = self._contexto()
        c.secciones = [("Tu equipo", [("Equipo", "Laptop Lenovo")])]
        m = construir_mensaje(TipoNotificacionCliente.ORDEN_SERVICIO, CanalNotificacion.CORREO, c)
        assert m.html and "¡Recibimos tu equipo!" in m.html and "<strong>K7M2Q9</strong>" in m.html
        correo = CorreoSmtp(Configuracion())._construir("maria@correo.ec", m)
        embebidas = {p["Content-ID"] for p in correo.walk() if p.get_content_maintype() == "image"}
        # Solo el logo: con las imagenes bloqueadas (por ejemplo en spam) el correo se lee completo
        assert embebidas == {"<pie>"}
        imagenes = [p for p in correo.walk() if p.get_content_maintype() == "image"]
        assert all(p.get_content_disposition() == "inline" for p in imagenes)  # no son adjuntos
        dominio = Configuracion().smtp_remitente.rpartition("@")[2].rstrip(">")
        assert correo["Date"] and str(correo["Message-ID"]).endswith(f"@{dominio}>")
        assert "https://taller.ec/seguimiento?codigo=K7M2Q9" in m.texto  # el texto plano no cambia

    def test_correos_sin_direccion_telefono_ni_horario(self) -> None:
        c = self._contexto()
        c.usuario, c.contrasena = "abayasc", "Kx7mP2qR9tWz"
        mensajes = [
            construir_mensaje(tipo, CanalNotificacion.CORREO, c)
            for tipo in TipoNotificacionCliente
            if tipo != TipoNotificacionCliente.CAMBIO_ESTADO  # solo se envia por WhatsApp
        ]
        mensajes.append(mensaje_bienvenida_tecnico(c))
        for m in mensajes:
            for contenido in (m.texto, m.html or ""):
                assert "Av. República" not in contenido and "0987654321" not in contenido
                assert HORARIO_ATENCION not in contenido
                assert "presupuesto" not in contenido.lower()  # seccion 18: siempre "orden de trabajo"

    def test_terminos_en_items(self) -> None:
        assert items_terminos("TÉRMINOS\n\na) Uno\nsigue\n\nb) Dos") == [("a", "Uno sigue"), ("b", "Dos")]
        assert items_terminos("Sin letras") == [("a", "Sin letras")]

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
