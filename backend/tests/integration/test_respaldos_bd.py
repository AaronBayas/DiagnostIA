"""Respaldo real: se genera con pg_dump, se restaura en otra base y los datos coinciden."""

import shutil
from pathlib import Path

import psycopg
import pytest

from app.core.reloj import ahora
from app.services.respaldos import RespaldosServicio, ejecutar_proceso, entorno_pg

pytestmark = [
    pytest.mark.integracion,
    pytest.mark.skipif(shutil.which("pg_dump") is None, reason="requiere el cliente de PostgreSQL"),
]


async def test_el_respaldo_se_puede_restaurar(postgres: str, tmp_path: Path) -> None:
    archivo = await RespaldosServicio(tmp_path, postgres).crear(ahora())
    directa = postgres.replace("postgresql+psycopg://", "postgresql://")
    with psycopg.connect(directa, autocommit=True) as c:
        c.execute("CREATE DATABASE restaurada")
        esperado = c.execute("SELECT count(*) FROM mae_marcas").fetchone()
    entorno = {**entorno_pg(postgres), "PGDATABASE": "restaurada"}
    # PostgreSQL 16 de las pruebas no conoce transaction_timeout, que emite el cliente 17; por eso sin --exit-on-error
    await ejecutar_proceso(
        ["pg_restore", "--no-owner", "--no-acl", "--dbname=restaurada", str(archivo)], entorno
    )
    with psycopg.connect(directa.rsplit("/", 1)[0] + "/restaurada") as c:
        assert c.execute("SELECT count(*) FROM mae_marcas").fetchone() == esperado
        disparadores = c.execute("SELECT count(*) FROM pg_trigger WHERE NOT tgisinternal").fetchone()
    with psycopg.connect(directa) as c:
        assert c.execute("SELECT count(*) FROM pg_trigger WHERE NOT tgisinternal").fetchone() == disparadores
    assert esperado and esperado[0] > 0
