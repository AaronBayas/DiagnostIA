"""Datos para las alertas de seguridad y la recuperacion de contrasena del personal.

USR_ULTIMA_IP y USR_ULTIMO_NAVEGADOR guardan desde donde fue el ultimo acceso, para avisar por correo
cuando alguien entra desde otro equipo o red. USR_FECHA_SOLICITUD_RECUPERACION limita el envio de
enlaces de recuperacion a uno cada pocos minutos por usuario. El SQL de la seccion 8 se conserva tal cual.

Revision ID: 0003
Revises: 0002
Create Date: 2026-10-28
"""

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE MAE_USUARIOS "
        "ADD COLUMN USR_ULTIMA_IP VARCHAR(45), "
        "ADD COLUMN USR_ULTIMO_NAVEGADOR VARCHAR(120), "
        "ADD COLUMN USR_FECHA_SOLICITUD_RECUPERACION TIMESTAMPTZ"
    )
    op.execute("COMMENT ON COLUMN MAE_USUARIOS.USR_ULTIMA_IP IS 'IP del ultimo acceso exitoso'")
    op.execute(
        "COMMENT ON COLUMN MAE_USUARIOS.USR_ULTIMO_NAVEGADOR IS 'Navegador y sistema del ultimo acceso exitoso'"
    )
    op.execute(
        "COMMENT ON COLUMN MAE_USUARIOS.USR_FECHA_SOLICITUD_RECUPERACION IS "
        "'Ultimo envio de un enlace de recuperacion de contrasena'"
    )


def downgrade() -> None:
    op.execute(
        "ALTER TABLE MAE_USUARIOS "
        "DROP COLUMN USR_ULTIMA_IP, "
        "DROP COLUMN USR_ULTIMO_NAVEGADOR, "
        "DROP COLUMN USR_FECHA_SOLICITUD_RECUPERACION"
    )
