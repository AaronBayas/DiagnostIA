"""Catalogos, configuracion del taller y terminos vigentes."""

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import EstadoRegistro
from app.models import CatalogoDanio, ConfiguracionTaller, Marca, TerminosCondiciones, TipoDispositivo


class CatalogosRepositorio:
    def __init__(self, sesion: AsyncSession) -> None:
        self.s = sesion

    async def tipos_activos(self) -> list[TipoDispositivo]:
        consulta = (
            select(TipoDispositivo)
            .where(TipoDispositivo.tdi_estado == EstadoRegistro.ACTIVO)
            .order_by(TipoDispositivo.tdi_id)
        )
        return list((await self.s.execute(consulta)).scalars())

    async def tipo(self, tdi_id: int) -> TipoDispositivo | None:
        tipo = await self.s.get(TipoDispositivo, tdi_id)
        return tipo if tipo and tipo.tdi_estado == EstadoRegistro.ACTIVO else None

    async def marcas(self, texto: str | None = None) -> list[Marca]:
        consulta = select(Marca).where(Marca.mar_estado == EstadoRegistro.ACTIVO).order_by(Marca.mar_nombre)
        if texto:
            consulta = consulta.where(Marca.mar_nombre.ilike(f"%{texto}%"))
        return list((await self.s.execute(consulta)).scalars())

    async def marca(self, mar_id: int) -> Marca | None:
        marca = await self.s.get(Marca, mar_id)
        return marca if marca and marca.mar_estado == EstadoRegistro.ACTIVO else None

    async def danios(self, tdi_id: int) -> list[CatalogoDanio]:
        """Danios comunes activos de un tipo de equipo, en el orden del catalogo."""
        consulta = (
            select(CatalogoDanio)
            .where(CatalogoDanio.tdi_id == tdi_id, CatalogoDanio.cda_estado == EstadoRegistro.ACTIVO)
            .order_by(CatalogoDanio.cda_orden, CatalogoDanio.cda_nombre)
        )
        return list((await self.s.execute(consulta)).scalars())

    async def danio(self, cda_id: int) -> CatalogoDanio | None:
        danio = await self.s.get(CatalogoDanio, cda_id)
        return danio if danio and danio.cda_estado == EstadoRegistro.ACTIVO else None

    async def marca_por_nombre(self, nombre: str) -> Marca | None:
        consulta = select(Marca).where(func.lower(Marca.mar_nombre) == nombre.strip().lower())
        return (await self.s.execute(consulta)).scalar()

    async def crear_marca(self, nombre: str) -> Marca:
        marca = Marca(mar_nombre=nombre.strip())
        self.s.add(marca)
        await self.s.flush()
        return marca

    async def configuracion(self) -> ConfiguracionTaller:
        cfg = await self.s.get(ConfiguracionTaller, 1)
        if cfg is None:
            raise RuntimeError("Falta la fila de MAE_CONFIGURACION_TALLER (ejecuta 05_semilla.sql).")
        return cfg

    async def terminos_vigentes(self) -> TerminosCondiciones:
        consulta = select(TerminosCondiciones).where(TerminosCondiciones.tyc_estado == EstadoRegistro.ACTIVO)
        terminos = (await self.s.execute(consulta)).scalar()
        if terminos is None:
            raise RuntimeError("No hay términos y condiciones vigentes.")
        return terminos

    async def terminos(self, tyc_id: int) -> TerminosCondiciones | None:
        return await self.s.get(TerminosCondiciones, tyc_id)
