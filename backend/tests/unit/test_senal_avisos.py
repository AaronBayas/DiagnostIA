"""Un aviso nuevo despierta al trabajador sin esperar el ciclo de 15 s."""

import asyncio
import time

from app.db.sesion import CLAVE_AVISOS_NUEVOS, _confirmar
from app.workers import senal


class SesionFalsa:
    def __init__(self) -> None:
        self.info: dict[str, object] = {}
        self.confirmada = False

    async def commit(self) -> None:
        self.confirmada = True


async def test_un_aviso_confirmado_despierta_al_trabajador_al_instante() -> None:
    evento = senal.activar()
    try:
        sesion = SesionFalsa()
        sesion.info[CLAVE_AVISOS_NUEVOS] = True
        inicio = time.monotonic()
        espera = asyncio.create_task(senal.esperar(evento, 15))
        await asyncio.sleep(0)
        await _confirmar(sesion)  # type: ignore[arg-type]
        await espera
        assert sesion.confirmada
        assert time.monotonic() - inicio < 1
        assert CLAVE_AVISOS_NUEVOS not in sesion.info
        assert not evento.is_set()  # queda lista para el siguiente aviso
    finally:
        senal.desactivar()


async def test_sin_avisos_nuevos_el_trabajador_espera_el_ciclo() -> None:
    evento = senal.activar()
    try:
        await _confirmar(SesionFalsa())  # type: ignore[arg-type]
        inicio = time.monotonic()
        await senal.esperar(evento, 0.2)
        assert time.monotonic() - inicio >= 0.19
    finally:
        senal.desactivar()


def test_despertar_sin_trabajador_no_falla() -> None:
    senal.desactivar()
    senal.despertar()
