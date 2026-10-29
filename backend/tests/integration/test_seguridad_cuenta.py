"""Recuperacion de contrasena por correo y alertas de seguridad de la cuenta del personal (en orden)."""

import re
from typing import Any

import httpx
import pytest

from app.adapters.messaging.puerto import Mensaje
from app.domain.enums import CanalNotificacion
from app.services.alertas import esperar_envios

pytestmark = pytest.mark.integracion

CORREO = "lucia.segura@diagnostia.ec"
CHROME_WINDOWS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/130.0.0.0 Safari/537.36"
}
FIREFOX_ANDROID = {"User-Agent": "Mozilla/5.0 (Android 14; Mobile; rv:131.0) Gecko/131.0 Firefox/131.0"}
E: dict[str, Any] = {}


async def _correos(canales: Any, asunto: str) -> list[Mensaje]:
    await esperar_envios()
    return [m for d, m in canales[CanalNotificacion.CORREO].enviados if d == CORREO and asunto in m.asunto]


def _token(mensaje: Mensaje) -> str:
    coincidencia = re.search(r"/restablecer-contrasena#([\w.-]+)", mensaje.texto)
    assert coincidencia, "el correo no trae el enlace de recuperacion"
    return coincidencia.group(1)


async def _ingresar(cliente: httpx.AsyncClient, clave: str, cabeceras: dict[str, str]) -> httpx.Response:
    return await cliente.post(
        "/auth/login", json={"usuario": E["usuario"], "contrasena": clave}, headers=cabeceras
    )


async def test_1_primer_acceso_y_cambio_de_provisional_no_avisan(
    admin: httpx.AsyncClient, crear_cliente: Any, canales: Any
) -> None:
    tipos = (await admin.get("/catalogos/tipos-dispositivo")).json()
    creado = await admin.post(
        "/admin/tecnicos",
        json={
            "nombres": "Lucía",
            "primer_apellido": "Segura",
            "segundo_apellido": "Mora",
            "correo": CORREO,
            "especialidades": [tipos[0]["id"]],
        },
    )
    assert creado.status_code == 201, creado.text
    E["usuario"] = creado.json()["tecnico"]["usuario"]
    cliente: httpx.AsyncClient = crear_cliente()
    assert (
        await _ingresar(cliente, creado.json()["contrasena_provisional"], CHROME_WINDOWS)
    ).status_code == 200
    r = await cliente.post(
        "/auth/cambiar-contrasena", json={"nueva": "Segura2026", "confirmacion": "Segura2026"}
    )
    assert r.status_code == 200, r.text
    E["clave"] = "Segura2026"
    assert await _correos(canales, "Nuevo inicio") == []
    assert await _correos(canales, "cambió") == []


async def test_2_acceso_desde_otro_equipo_avisa(crear_cliente: Any, canales: Any) -> None:
    mismo: httpx.AsyncClient = crear_cliente()
    assert (await _ingresar(mismo, E["clave"], CHROME_WINDOWS)).status_code == 200
    assert await _correos(canales, "Nuevo inicio") == []

    otro: httpx.AsyncClient = crear_cliente()
    assert (await _ingresar(otro, E["clave"], FIREFOX_ANDROID)).status_code == 200
    avisos = await _correos(canales, "Nuevo inicio")
    assert len(avisos) == 1
    assert avisos[0].html is not None and "Firefox en Android" in avisos[0].html
    assert "/recuperar-contrasena" in avisos[0].texto
    E["sesion_abierta"] = otro


async def test_3_bloqueo_avisa_una_sola_vez(crear_cliente: Any, canales: Any) -> None:
    cliente: httpx.AsyncClient = crear_cliente()
    for _ in range(4):
        assert (await _ingresar(cliente, "mala1234", FIREFOX_ANDROID)).status_code == 401
    assert await _correos(canales, "Bloqueamos") == []
    quinto = await _ingresar(cliente, "mala1234", FIREFOX_ANDROID)
    assert quinto.status_code == 429
    assert len(await _correos(canales, "Bloqueamos")) == 1
    # Mientras dura el bloqueo no se vuelve a avisar, ni siquiera con la contrasena correcta
    assert (await _ingresar(cliente, E["clave"], FIREFOX_ANDROID)).status_code == 429
    assert len(await _correos(canales, "Bloqueamos")) == 1


async def test_4_solicitar_recuperacion_responde_igual_y_limita_envios(
    crear_cliente: Any, canales: Any
) -> None:
    cliente: httpx.AsyncClient = crear_cliente()
    for identificador in ("nadie", "nadie@diagnostia.ec", ""):
        r = await cliente.post("/auth/recuperar", json={"identificador": identificador})
        assert r.status_code == (422 if not identificador else 200), r.text
    assert await _correos(canales, "Restablece") == []

    por_correo = await cliente.post("/auth/recuperar", json={"identificador": CORREO.upper()})
    assert por_correo.json() == {"ok": True}
    enlaces = await _correos(canales, "Restablece")
    assert len(enlaces) == 1
    E["token"] = _token(enlaces[0])

    # Un segundo pedido dentro de los minutos de espera responde igual pero no envia otro correo
    por_usuario = await cliente.post("/auth/recuperar", json={"identificador": E["usuario"]})
    assert por_usuario.json() == {"ok": True}
    assert len(await _correos(canales, "Restablece")) == 1


async def test_5_restablecer_cambia_la_clave_desbloquea_y_revoca(crear_cliente: Any, canales: Any) -> None:
    cliente: httpx.AsyncClient = crear_cliente()
    validado = await cliente.post("/auth/recuperacion/validar", json={"token": E["token"]})
    assert validado.status_code == 200 and validado.json() == {"nombres": "Lucía", "usuario": E["usuario"]}

    debil = await cliente.post(
        "/auth/restablecer", json={"token": E["token"], "nueva": "corta", "confirmacion": "corta"}
    )
    assert debil.status_code == 422
    repetida = await cliente.post(
        "/auth/restablecer", json={"token": E["token"], "nueva": E["clave"], "confirmacion": E["clave"]}
    )
    assert repetida.status_code == 409 and repetida.json()["error"]["codigo"] == "CONTRASENA_REPETIDA"

    r = await cliente.post(
        "/auth/restablecer", json={"token": E["token"], "nueva": "Nueva2026x", "confirmacion": "Nueva2026x"}
    )
    assert r.status_code == 200, r.text
    assert len(await _correos(canales, "cambió")) == 1

    # Un solo uso: el mismo enlace ya no sirve
    for ruta, cuerpo in (
        ("/auth/recuperacion/validar", {"token": E["token"]}),
        ("/auth/restablecer", {"token": E["token"], "nueva": "Otra2026x", "confirmacion": "Otra2026x"}),
    ):
        reuso = await cliente.post(ruta, json=cuerpo)
        assert reuso.status_code == 409 and reuso.json()["error"]["codigo"] == "ENLACE_INVALIDO"

    # La sesion abierta antes del cambio queda revocada
    sesion_abierta: httpx.AsyncClient = E["sesion_abierta"]
    yo = await sesion_abierta.get("/auth/me")
    assert yo.status_code == 401 and yo.json()["error"]["codigo"] == "SESION_REVOCADA"

    # El bloqueo del paso 3 se levanto y solo sirve la contrasena nueva
    assert (await _ingresar(crear_cliente(), E["clave"], CHROME_WINDOWS)).status_code == 401
    assert (await _ingresar(crear_cliente(), "Nueva2026x", CHROME_WINDOWS)).status_code == 200


async def test_6_tokens_ajenos_no_sirven_para_restablecer(crear_cliente: Any) -> None:
    cliente: httpx.AsyncClient = crear_cliente()
    assert (await _ingresar(cliente, "Nueva2026x", CHROME_WINDOWS)).status_code == 200
    acceso = cliente.cookies.get("dg_access")
    assert acceso
    for token in (acceso, "x" * 40):
        r = await cliente.post("/auth/recuperacion/validar", json={"token": token})
        assert r.status_code == 409 and r.json()["error"]["codigo"] == "ENLACE_INVALIDO"
