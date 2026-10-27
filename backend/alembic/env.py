"""Entorno de Alembic. Usa el driver psycopg 3 en modo sincrono con la misma DATABASE_URL."""

from logging.config import fileConfig

from sqlalchemy import create_engine, pool

from alembic import context
from app.core.config import obtener_configuracion

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)


def url_bd() -> str:
    return config.get_main_option("sqlalchemy.url") or obtener_configuracion().database_url


def run_migrations_offline() -> None:
    context.configure(url=url_bd(), literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    motor = create_engine(url_bd(), poolclass=pool.NullPool)
    with motor.connect() as conexion:
        context.configure(connection=conexion)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
