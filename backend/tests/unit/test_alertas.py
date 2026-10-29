import pytest

from app.adapters.messaging.plantillas import (
    ACENTO_PERSONAL,
    ContextoMensaje,
    ContrasenaCambiada,
    CuentaBloqueada,
    NuevoInicioSesion,
    RecuperacionContrasena,
    mensaje_personal,
)
from app.services.alertas import describir_navegador


@pytest.mark.parametrize(
    ("agente", "esperado"),
    [
        (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/130.0.0.0 Safari/537.36",
            "Chrome en Windows",
        ),
        (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/130.0.0.0 Safari/537.36 Edg/130.0.0.0",
            "Edge en Windows",
        ),
        ("Mozilla/5.0 (Android 14; Mobile; rv:131.0) Gecko/131.0 Firefox/131.0", "Firefox en Android"),
        (
            "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
            "Version/17.5 Mobile/15E148 Safari/604.1",
            "Safari en iOS",
        ),
        ("python-httpx/0.28.1", "python-httpx/0.28.1"),
        (None, "Desconocido"),
    ],
)
def test_describir_navegador(agente: str | None, esperado: str) -> None:
    assert describir_navegador(agente) == esperado


def test_la_version_del_navegador_no_cuenta_como_equipo_nuevo() -> None:
    base = "Mozilla/5.0 (Windows NT 10.0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{} Safari/537.36"
    assert describir_navegador(base.format("129.0")) == describir_navegador(base.format("131.0"))


def _contexto() -> ContextoMensaje:
    return ContextoMensaje(
        negocio="DiagnostIA",
        nombre="Lucía",
        url_publica="https://taller.ec",
        usuario="lsegura",
        momento="28/10/2026 18:40",
        ip="190.12.34.56",
        navegador="Firefox en Android",
        token="abc.def.ghi",
        fecha_expiracion="28/10/2026 19:10",
    )


def test_recuperacion_lleva_el_token_en_el_fragmento() -> None:
    mensaje = mensaje_personal(RecuperacionContrasena(), _contexto())
    assert "https://taller.ec/restablecer-contrasena#abc.def.ghi" in mensaje.texto
    assert "lsegura" in mensaje.texto and "28/10/2026 19:10" in mensaje.texto
    assert mensaje.html is not None and "restablecer-contrasena#abc.def.ghi" in mensaje.html


@pytest.mark.parametrize("plantilla", [NuevoInicioSesion(), CuentaBloqueada(), ContrasenaCambiada()])
def test_alertas_muestran_el_origen_y_enlazan_a_recuperar(plantilla: object) -> None:
    contexto = _contexto()
    mensaje = mensaje_personal(plantilla, contexto)  # type: ignore[arg-type]
    assert "https://taller.ec/recuperar-contrasena" in mensaje.texto
    assert mensaje.html is not None
    assert "190.12.34.56" in mensaje.html and "Firefox en Android" in mensaje.html
    assert contexto.acento == ACENTO_PERSONAL
    assert "#abc" not in mensaje.texto
