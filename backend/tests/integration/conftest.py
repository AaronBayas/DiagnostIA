"""PostgreSQL real (testcontainers) con el SQL de la seccion 8 y la app con adaptadores falsos."""

import asyncio
import os
import re
import selectors
import sys
from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from alembic.config import Config
from testcontainers.postgres import PostgresContainer

from alembic import command
from app.adapters.ai.falso import FalsoDiagnostico
from app.adapters.messaging.puerto import ErrorEnvio, Mensaje
from app.adapters.storage.almacenamiento import DiscoLocal
from app.domain.enums import CanalNotificacion

RAIZ_BACKEND = Path(__file__).resolve().parents[2]
CABECERAS = {"X-Requested-With": "DiagnostIA"}


@pytest.fixture(scope="session")
def event_loop_policy() -> asyncio.AbstractEventLoopPolicy:
    if sys.platform == "win32":

        class Politica(asyncio.DefaultEventLoopPolicy):
            def new_event_loop(self) -> asyncio.AbstractEventLoop:
                return asyncio.SelectorEventLoop(selectors.SelectSelector())

        return Politica()
    return asyncio.DefaultEventLoopPolicy()


class CanalCaptura:
    """Guarda los mensajes; `fallar` simula la caida del proveedor."""

    def __init__(self, canal: CanalNotificacion) -> None:
        self.canal = canal
        self.enviados: list[tuple[str, Mensaje]] = []
        self.fallar = False

    async def enviar(self, destinatario: str, mensaje: Mensaje) -> str:
        if self.fallar:
            raise ErrorEnvio("Proveedor caído.")
        self.enviados.append((destinatario, mensaje))
        return f"id-{len(self.enviados)}"

    def ultimo_token(self) -> str:
        coincidencia = re.search(r"/confirmar-ingreso/([\w-]+)", self.enviados[-1][1].texto)
        assert coincidencia, "el correo no trae enlace de confirmacion"
        return coincidencia.group(1)


class PdfFalso:
    def generar(self, plantilla: str, contexto: dict[str, Any]) -> bytes:
        return b"%PDF-1.7 " + contexto["o"]["numero"].encode()


@pytest.fixture(scope="session")
def postgres() -> Iterator[str]:
    with PostgresContainer("postgres:16-alpine", driver="psycopg") as contenedor:
        url = contenedor.get_connection_url()
        os.environ["DATABASE_URL"] = url
        os.environ["APP_ENV"] = "test"
        configuracion = Config(str(RAIZ_BACKEND / "alembic.ini"))
        configuracion.set_main_option("script_location", str(RAIZ_BACKEND / "alembic"))
        configuracion.set_main_option("sqlalchemy.url", url)
        command.upgrade(configuracion, "head")
        yield url


@pytest.fixture(scope="session")
def canales() -> dict[CanalNotificacion, CanalCaptura]:
    return {c: CanalCaptura(c) for c in CanalNotificacion}


@pytest.fixture(scope="session")
async def app(
    postgres: str, canales: dict[CanalNotificacion, CanalCaptura], tmp_path_factory: pytest.TempPathFactory
) -> AsyncIterator[Any]:
    from app.core.config import obtener_configuracion
    from app.db.sesion import cerrar_motor
    from app.main import crear_app
    from app.services.contexto import Adaptadores

    obtener_configuracion.cache_clear()
    await cerrar_motor()
    cfg = obtener_configuracion()
    adaptadores = Adaptadores(
        configuracion=cfg,
        ia=FalsoDiagnostico(),
        canales=canales,  # type: ignore[arg-type]
        almacenamiento=DiscoLocal(str(tmp_path_factory.mktemp("storage"))),
        pdf=PdfFalso(),
    )
    aplicacion = crear_app(adaptadores, con_trabajador=False)
    aplicacion.state.adaptadores = adaptadores
    yield aplicacion
    await cerrar_motor()


@pytest.fixture(scope="session")
async def crear_cliente(app: Any) -> AsyncIterator[Any]:
    clientes: list[httpx.AsyncClient] = []

    def _nuevo() -> httpx.AsyncClient:
        cliente = httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test/api/v1", headers=CABECERAS
        )
        clientes.append(cliente)
        return cliente

    yield _nuevo
    for cliente in clientes:
        await cliente.aclose()


@pytest.fixture(scope="session")
async def admin(crear_cliente: Any, postgres: str) -> httpx.AsyncClient:
    from app.cli import crear_admin

    await crear_admin("admin", "admin@diagnostia.ec", "Ana", "Paredes", "Admin2026!")
    cliente: httpx.AsyncClient = crear_cliente()
    respuesta = await cliente.post("/auth/login", json={"usuario": "admin", "contrasena": "Admin2026!"})
    assert respuesta.status_code == 200, respuesta.text
    return cliente
