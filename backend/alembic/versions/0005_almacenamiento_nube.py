"""Almacenamiento de archivos e imagenes en base de datos en la nube (Neon).

- TRA_ARCHIVOS_ALMACENAMIENTO (ARC): almacena archivos binarios (fotos de tickets, fotos de perfil,
  archivos temporales) directamente en la base de datos de Neon en la nube para que esten
  disponibles y sincronizados desde cualquier dispositivo o navegador.

Revision ID: 0005
Revises: 0004
Create Date: 2026-11-10
"""

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def _sql(sentencia: str) -> None:
    conexion = op.get_bind().connection.dbapi_connection
    assert conexion is not None
    with conexion.cursor() as cursor:
        cursor.execute(sentencia)


def upgrade() -> None:
    _sql(
        """
        CREATE TABLE TRA_ARCHIVOS_ALMACENAMIENTO (
          ARC_ID BIGINT GENERATED ALWAYS AS IDENTITY,
          ARC_CLAVE VARCHAR(500) NOT NULL,
          ARC_CONTENIDO BYTEA NOT NULL,
          ARC_TAMANO_BYTES INTEGER NOT NULL,
          ARC_TIPO_MIME VARCHAR(100) NOT NULL,
          ARC_ESTADO ESTADO_REGISTRO NOT NULL DEFAULT 'ACTIVO',
          ARC_FECHA_CREACION TIMESTAMPTZ NOT NULL DEFAULT now(),
          ARC_FECHA_ACTUALIZACION TIMESTAMPTZ NOT NULL DEFAULT now(),
          CONSTRAINT PK_TRA_ARCHIVOS_ALMACENAMIENTO PRIMARY KEY (ARC_ID),
          CONSTRAINT UQ_ARC_CLAVE UNIQUE (ARC_CLAVE)
        )
        """
    )
    _sql("CREATE INDEX IDX_ARC_CLAVE ON TRA_ARCHIVOS_ALMACENAMIENTO (ARC_CLAVE)")
    _sql("CREATE INDEX IDX_ARC_FECHA_CREACION ON TRA_ARCHIVOS_ALMACENAMIENTO (ARC_FECHA_CREACION)")
    _sql(
        "CREATE TRIGGER TRG_TRA_ARCHIVOS_ALMACENAMIENTO_FECHA_ACT BEFORE UPDATE ON TRA_ARCHIVOS_ALMACENAMIENTO "
        "FOR EACH ROW EXECUTE FUNCTION FN_FECHA_ACTUALIZACION('arc_fecha_actualizacion')"
    )


def downgrade() -> None:
    _sql("DROP TRIGGER IF EXISTS TRG_TRA_ARCHIVOS_ALMACENAMIENTO_FECHA_ACT ON TRA_ARCHIVOS_ALMACENAMIENTO")
    _sql("DROP TABLE IF EXISTS TRA_ARCHIVOS_ALMACENAMIENTO")

