"""AlmacenamientoBD (migracion 0005): archivos en la base con copia en el disco, contra PostgreSQL real."""

import logging
import uuid
from collections.abc import AsyncIterator
from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.adapters.storage.almacenamiento import AlmacenamientoBD, DiscoLocal
from app.core.reloj import ahora
from app.models import ArchivoAlmacenamiento

pytestmark = pytest.mark.integracion

PNG = b"\x89PNG\r\n\x1a\n" + b"contenido-de-prueba"


@pytest.fixture
async def fabrica(postgres: str) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    motor = create_async_engine(postgres)
    yield async_sessionmaker(motor, expire_on_commit=False)
    await motor.dispose()


@pytest.fixture
def carpeta() -> str:
    """Carpeta unica por prueba: la base de pruebas se comparte entre todas."""
    return f"prueba-{uuid.uuid4().hex[:8]}"


async def test_guarda_en_la_base_con_copia_local(
    fabrica: async_sessionmaker[AsyncSession], tmp_path: Path, carpeta: str
) -> None:
    disco = DiscoLocal(str(tmp_path))
    bd = AlmacenamientoBD(fabrica, disco)
    clave = await bd.guardar(carpeta, PNG, "png")
    assert await bd.leer(clave) == PNG and await bd.existe(clave)
    assert await disco.leer(clave) == PNG
    # Otro equipo sin copia local lee lo mismo desde la base
    assert await AlmacenamientoBD(fabrica, DiscoLocal(str(tmp_path / "otro"))).leer(clave) == PNG


async def test_mover_cambia_la_clave_en_la_base_y_en_el_disco(
    fabrica: async_sessionmaker[AsyncSession], tmp_path: Path, carpeta: str
) -> None:
    disco = DiscoLocal(str(tmp_path))
    bd = AlmacenamientoBD(fabrica, disco)
    clave = await bd.guardar("temporales", PNG, "png")
    nueva = await bd.mover(clave, f"tickets/{carpeta}")
    assert nueva == f"tickets/{carpeta}/{Path(clave).name}"
    assert await AlmacenamientoBD(fabrica).leer(nueva) == PNG
    assert not await AlmacenamientoBD(fabrica).existe(clave)
    assert await disco.existe(nueva) and not await disco.existe(clave)


async def test_lee_del_disco_lo_que_no_esta_en_la_base_y_lo_sube(
    fabrica: async_sessionmaker[AsyncSession], tmp_path: Path, carpeta: str
) -> None:
    disco = DiscoLocal(str(tmp_path))
    clave = await disco.guardar(carpeta, PNG, "png")  # archivo anterior a la migracion 0005
    sin_disco = AlmacenamientoBD(fabrica)
    assert not await sin_disco.existe(clave)
    assert await AlmacenamientoBD(fabrica, disco).leer(clave) == PNG
    assert await sin_disco.leer(clave) == PNG  # quedo subido
    with pytest.raises(FileNotFoundError):
        await sin_disco.leer(f"{carpeta}/no-existe.png")


async def test_sincronizar_sube_solo_lo_que_falta(
    fabrica: async_sessionmaker[AsyncSession], tmp_path: Path, carpeta: str
) -> None:
    disco = DiscoLocal(str(tmp_path))
    claves = [await disco.guardar(carpeta, PNG, "png") for _ in range(3)]
    bd = AlmacenamientoBD(fabrica, disco)
    assert await bd.sincronizar_desde_disco(tmp_path) == 3
    assert await bd.sincronizar_desde_disco(tmp_path) == 0
    assert [await AlmacenamientoBD(fabrica).leer(c) for c in claves] == [PNG] * 3
    assert await bd.sincronizar_desde_disco(tmp_path / "no-existe") == 0


async def test_eliminar_antiguos_solo_borra_los_vencidos_de_la_carpeta(
    fabrica: async_sessionmaker[AsyncSession], carpeta: str
) -> None:
    bd = AlmacenamientoBD(fabrica)
    vieja, reciente = [await bd.guardar(carpeta, PNG, "png") for _ in range(2)]
    otra = await bd.guardar(f"{carpeta}-otra", PNG, "png")
    async with fabrica() as sesion:
        for clave in (vieja, otra):
            await sesion.execute(
                update(ArchivoAlmacenamiento)
                .where(ArchivoAlmacenamiento.arc_clave == clave)
                .values(arc_fecha_creacion=ahora() - timedelta(days=3))
            )
        await sesion.commit()
    assert await bd.eliminar_antiguos(carpeta, timedelta(hours=48)) == 1
    assert not await bd.existe(vieja) and await bd.existe(reciente) and await bd.existe(otra)


async def test_si_falla_la_copia_local_guarda_igual_y_lo_registra(
    fabrica: async_sessionmaker[AsyncSession],
    tmp_path: Path,
    carpeta: str,
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    disco = DiscoLocal(str(tmp_path))

    async def disco_lleno(clave: str, contenido: bytes) -> None:
        raise OSError("No queda espacio en el disco")

    monkeypatch.setattr(disco, "escribir", disco_lleno)
    # Alembic (fileConfig) desactiva los loggers creados antes de migrar la base de pruebas, en el mismo
    # proceso; en produccion migra un comando aparte, antes de uvicorn, y el logger queda activo
    monkeypatch.setattr(logging.getLogger("almacenamiento"), "disabled", False)
    with caplog.at_level(logging.WARNING, logger="almacenamiento"):
        clave = await AlmacenamientoBD(fabrica, disco).guardar(carpeta, PNG, "png")
    assert await AlmacenamientoBD(fabrica).leer(clave) == PNG
    assert any("copia local" in r.getMessage() and r.exc_info for r in caplog.records)
