"""El sistema pasa a llamarse DiagnostIA en lugar de Servitec (nombre y correo de contacto).

El SQL de la seccion 8 (05_semilla.sql) se conserva tal cual; esta migracion cambia el dato despues.
Solo actualiza la fila si conserva el valor original, para no pisar un cambio hecho por el taller.

Revision ID: 0002
Revises: 0001
Create Date: 2026-10-27
"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "UPDATE MAE_CONFIGURACION_TALLER "
        "SET CFG_NOMBRE_NEGOCIO = 'DiagnostIA', CFG_CORREO_CONTACTO = 'contacto@diagnostia.ec' "
        "WHERE CFG_ID = 1 AND CFG_NOMBRE_NEGOCIO = 'Servitec'"
    )


def downgrade() -> None:
    op.execute(
        "UPDATE MAE_CONFIGURACION_TALLER "
        "SET CFG_NOMBRE_NEGOCIO = 'Servitec', CFG_CORREO_CONTACTO = 'contacto@servitec.ec' "
        "WHERE CFG_ID = 1 AND CFG_NOMBRE_NEGOCIO = 'DiagnostIA'"
    )
