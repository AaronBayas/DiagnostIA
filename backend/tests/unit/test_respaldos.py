"""Respaldo automatico de la base: cuando toca, que archivo deja y que pasa si falla."""

import os
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from app.core.reloj import ZONA_LOCAL
from app.domain.respaldo import fecha_de_nombre, nombre_respaldo, toca_respaldo
from app.services.respaldos import ErrorRespaldo, RespaldosServicio, entorno_pg
from app.workers.respaldos import VigilanteRespaldos

URL = "postgresql+psycopg://ana:s%40creta@servidor.ec:6543/taller?sslmode=require&channel_binding=require"


def local(dia: int, hora: int = 0, minuto: int = 0) -> datetime:
    return datetime(2026, 11, dia, hora, minuto, tzinfo=ZONA_LOCAL)


def nombres(carpeta: Path, patron: str = "*") -> list[str]:
    return sorted(f.name for f in carpeta.glob(patron))


def escribir(comando: list[str], contenido: bytes) -> None:
    destino = next(c.removeprefix("--file=") for c in comando if c.startswith("--file="))
    Path(destino).write_bytes(contenido)


class Ejecutor:
    """Sustituye a pg_dump y pg_restore: escribe el archivo y responde lo que se le pida."""

    def __init__(self) -> None:
        self.comandos: list[list[str]] = []
        self.falla: dict[str, str] = {}
        self.contenido = b"PGDMP datos"

    async def __call__(self, comando: list[str], entorno: dict[str, str]) -> tuple[int, str]:
        self.comandos.append(comando)
        programa = comando[0]
        if programa == "pg_dump":
            escribir(comando, self.contenido)
        if programa in self.falla:
            return 1, self.falla[programa]
        return 0, ""


class Avisos:
    def __init__(self) -> None:
        self.motivos: list[str] = []

    async def __call__(self, motivo: str) -> None:
        self.motivos.append(motivo)


@pytest.fixture
def ejecutor() -> Ejecutor:
    return Ejecutor()


@pytest.fixture
def servicio(tmp_path: Path, ejecutor: Ejecutor) -> RespaldosServicio:
    return RespaldosServicio(tmp_path, URL, ejecutor)


def test_toca_a_las_22_hora_de_ecuador() -> None:
    assert not toca_respaldo(local(24, 21, 59), local(23, 22, 0))
    assert toca_respaldo(local(24, 22, 0), local(23, 22, 0))
    assert not toca_respaldo(local(24, 22, 5), local(24, 22, 0))


def test_recupera_el_respaldo_perdido_al_encender() -> None:
    assert toca_respaldo(local(24, 8), local(22, 22))
    assert toca_respaldo(local(24, 8), None)


def test_el_manual_de_la_manana_no_sustituye_al_de_la_noche() -> None:
    assert toca_respaldo(local(24, 22), local(24, 10, 15))


def test_nombre_y_fecha_son_inversos() -> None:
    assert nombre_respaldo(local(24, 22)) == "diagnostia_2026-11-24_220000.dump"
    assert fecha_de_nombre("diagnostia_2026-11-24_220000.dump") == local(24, 22)
    assert fecha_de_nombre("otra-cosa.dump") is None
    assert fecha_de_nombre("diagnostia_2026-99-24_220000.dump") is None


def test_la_clave_va_en_el_entorno() -> None:
    entorno = entorno_pg(URL)
    assert entorno["PGPASSWORD"] == "s@creta" and entorno["PGHOST"] == "servidor.ec"
    assert (entorno["PGPORT"], entorno["PGUSER"], entorno["PGDATABASE"]) == ("6543", "ana", "taller")
    assert entorno["PGSSLMODE"] == "require" and entorno["PGCHANNELBINDING"] == "require"


async def test_crea_y_verifica_el_archivo_completo(servicio: RespaldosServicio, ejecutor: Ejecutor) -> None:
    archivo = await servicio.crear(local(24, 22))
    assert archivo.name == "diagnostia_2026-11-24_220000.dump" and archivo.read_bytes() == ejecutor.contenido
    assert [c[0] for c in ejecutor.comandos] == ["pg_dump", "pg_restore"]
    assert all("creta" not in parte for comando in ejecutor.comandos for parte in comando)
    assert servicio.ultimo() == local(24, 22)
    assert "CORRECTO" in (archivo.parent / "registro.log").read_text(encoding="utf-8")


@pytest.mark.parametrize("programa", ["pg_dump", "pg_restore"])
async def test_si_falla_no_deja_archivo_ni_muestra_la_clave(
    servicio: RespaldosServicio, ejecutor: Ejecutor, tmp_path: Path, programa: str
) -> None:
    ejecutor.falla[programa] = "no conecta con clave s@creta"
    with pytest.raises(ErrorRespaldo) as error:
        await servicio.crear(local(24, 22))
    registro = (tmp_path / "registro.log").read_text(encoding="utf-8")
    assert "s@creta" not in str(error.value) and "s@creta" not in registro and "FALLO" in registro
    assert nombres(tmp_path) == ["registro.log"]


async def test_un_archivo_vacio_es_un_fallo(servicio: RespaldosServicio, ejecutor: Ejecutor) -> None:
    ejecutor.contenido = b""
    with pytest.raises(ErrorRespaldo):
        await servicio.crear(local(24, 22))
    assert servicio.ultimo() is None


async def test_conserva_los_siete_ultimos_y_no_toca_otros_archivos(
    servicio: RespaldosServicio, tmp_path: Path
) -> None:
    ajeno = tmp_path / "copia-del-env.txt"
    ajeno.write_text("mio", encoding="utf-8")
    for dia in range(10, 19):
        await servicio.crear(local(dia, 22))
    assert nombres(tmp_path, "*.dump") == [nombre_respaldo(local(dia, 22)) for dia in range(12, 19)]
    assert ajeno.exists()


async def test_un_fallo_no_borra_los_respaldos_buenos(
    servicio: RespaldosServicio, ejecutor: Ejecutor, tmp_path: Path
) -> None:
    for dia in range(10, 17):
        await servicio.crear(local(dia, 22))
    ejecutor.falla["pg_dump"] = "sin red"
    with pytest.raises(ErrorRespaldo):
        await servicio.crear(local(17, 22))
    assert len(nombres(tmp_path, "*.dump")) == 7


async def test_limpia_copias_a_medias_de_un_apagon_pero_no_una_en_curso(
    servicio: RespaldosServicio, tmp_path: Path
) -> None:
    abandonada, en_curso = (tmp_path / f"{nombre_respaldo(local(d, 22))}.parcial" for d in (20, 23))
    abandonada.write_bytes(b"x")
    en_curso.write_bytes(b"x")
    os.utime(abandonada, (0, 0))
    await servicio.crear(local(24, 22))
    assert nombres(tmp_path, "*.parcial") == [en_curso.name]


async def test_el_vigilante_respalda_una_sola_vez_por_noche(
    servicio: RespaldosServicio, ejecutor: Ejecutor
) -> None:
    vigilante = VigilanteRespaldos(servicio, Avisos())
    for minuto in range(3):
        await vigilante.revisar(local(24, 22, minuto))
    assert sum(c[0] == "pg_dump" for c in ejecutor.comandos) == 1


async def test_si_falla_reintenta_cada_hora_y_avisa_una_vez(
    servicio: RespaldosServicio, ejecutor: Ejecutor
) -> None:
    avisos = Avisos()
    vigilante = VigilanteRespaldos(servicio, avisos)
    ejecutor.falla["pg_dump"] = "sin red"
    inicio = local(24, 22)
    for minutos in (0, 1, 30, 60, 120):
        await vigilante.revisar(inicio + timedelta(minutes=minutos))
    assert sum(c[0] == "pg_dump" for c in ejecutor.comandos) == 3
    assert len(avisos.motivos) == 1
    ejecutor.falla.clear()
    await vigilante.revisar(inicio + timedelta(minutes=180))
    assert servicio.ultimo() == inicio + timedelta(minutes=180)


async def test_un_aviso_que_falla_no_detiene_al_vigilante(
    servicio: RespaldosServicio, ejecutor: Ejecutor
) -> None:
    async def avisar(motivo: str) -> None:
        raise RuntimeError("sin correo")

    ejecutor.falla["pg_dump"] = "sin red"
    await VigilanteRespaldos(servicio, avisar).revisar(local(24, 22))
