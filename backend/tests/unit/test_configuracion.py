"""En produccion la API no arranca con valores de ejemplo que la dejarian insegura."""

import pytest
from pydantic import ValidationError

from app.core.config import Configuracion

SECRETO_FUERTE = "Zq8" * 16
PUBLICA = "https://diagnostia.duckdns.org"


def produccion(**cambios: str) -> Configuracion:
    valores = {"app_env": "production", "jwt_secreto": SECRETO_FUERTE, "app_url_publica": PUBLICA}
    return Configuracion(**{**valores, **cambios})  # type: ignore[arg-type]


def test_produccion_con_valores_seguros_arranca() -> None:
    assert produccion().es_produccion


@pytest.mark.parametrize(
    "secreto",
    [Configuracion.model_fields["jwt_secreto"].default, "corto", "x" * 31],
    ids=["el-de-ejemplo", "corto", "31-caracteres"],
)
def test_produccion_rechaza_un_secreto_debil(secreto: str) -> None:
    with pytest.raises(ValidationError, match="JWT_SECRETO"):
        produccion(jwt_secreto=secreto)


@pytest.mark.parametrize("url", ["http://diagnostia.duckdns.org", "http://localhost:5173"])
def test_produccion_exige_https_en_la_direccion_publica(url: str) -> None:
    with pytest.raises(ValidationError, match="APP_URL_PUBLICA"):
        produccion(app_url_publica=url)


def test_en_desarrollo_se_permiten_los_valores_de_ejemplo() -> None:
    cfg = Configuracion(app_env="development", app_url_publica="http://localhost:5173")
    assert not cfg.es_produccion
