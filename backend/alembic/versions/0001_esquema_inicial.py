"""Esquema inicial DiagnostIA v5: ejecuta database/*.sql en orden (seccion 8).

Revision ID: 0001
Revises:
Create Date: 2026-10-27
"""

import os
from pathlib import Path

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

ARCHIVOS = (
    "01_esquema.sql",
    "02_indices_especiales.sql",
    "03_reglas.sql",
    "04_vistas.sql",
    "05_semilla.sql",
)


def carpeta_sql() -> Path:
    """database/ esta en la raiz del repositorio (local) o junto a la app (contenedor)."""
    aqui = Path(__file__).resolve()
    candidatos = [Path(os.environ["DIAGNOSTIA_SQL"])] if "DIAGNOSTIA_SQL" in os.environ else []
    candidatos += [aqui.parents[2] / "database", aqui.parents[3] / "database"]
    for carpeta in candidatos:
        if (carpeta / ARCHIVOS[0]).is_file():
            return carpeta
    raise FileNotFoundError("No se encontró la carpeta database/ con el SQL de la sección 8.")


def ejecutar_script(sql: str) -> None:
    # Se usa el cursor de psycopg sin parametros para admitir varios comandos y bloques DO $$...$$
    conexion = op.get_bind().connection.dbapi_connection
    assert conexion is not None
    with conexion.cursor() as cursor:
        cursor.execute(sql)


def upgrade() -> None:
    carpeta = carpeta_sql()
    for nombre in ARCHIVOS:
        ejecutar_script((carpeta / nombre).read_text(encoding="utf-8"))


def downgrade() -> None:
    ejecutar_script("DROP SCHEMA public CASCADE; CREATE SCHEMA public;")
