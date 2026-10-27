"""Diagnosticos de IA, sus imagenes y referencias, y diagnostico final."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import EstadoRegistro, EstadoSolicitudIA
from app.models import (
    DiagnosticoFinal,
    DiagnosticoIA,
    DiagnosticoIAImagen,
    ImagenTicket,
    ReferenciaDiagnostico,
)


class DiagnosticosRepositorio:
    def __init__(self, sesion: AsyncSession) -> None:
        self.s = sesion

    async def por_id(self, dia_id: int) -> DiagnosticoIA | None:
        diagnostico = await self.s.get(DiagnosticoIA, dia_id)
        return diagnostico if diagnostico and diagnostico.dia_estado == EstadoRegistro.ACTIVO else None

    async def agregar(self, diagnostico: DiagnosticoIA, imagenes: list[int]) -> DiagnosticoIA:
        self.s.add(diagnostico)
        await self.s.flush()
        for img_id in imagenes:
            self.s.add(DiagnosticoIAImagen(dia_id=diagnostico.dia_id, img_id=img_id))
        await self.s.flush()
        return diagnostico

    async def del_ticket(self, tkt_id: int) -> list[DiagnosticoIA]:
        consulta = (
            select(DiagnosticoIA)
            .where(DiagnosticoIA.tkt_id == tkt_id, DiagnosticoIA.dia_estado == EstadoRegistro.ACTIVO)
            .order_by(DiagnosticoIA.dia_fecha_creacion.desc())
        )
        return list((await self.s.execute(consulta)).scalars())

    async def imagenes(self, dia_ids: list[int]) -> dict[int, list[ImagenTicket]]:
        consulta = (
            select(DiagnosticoIAImagen.dia_id, ImagenTicket)
            .join(ImagenTicket, ImagenTicket.img_id == DiagnosticoIAImagen.img_id)
            .where(DiagnosticoIAImagen.dia_id.in_(dia_ids))
            .order_by(ImagenTicket.img_posicion)
        )
        resultado: dict[int, list[ImagenTicket]] = {i: [] for i in dia_ids}
        for dia_id, imagen in await self.s.execute(consulta):
            resultado[dia_id].append(imagen)
        return resultado

    async def referencias(self, dia_ids: list[int]) -> dict[int, list[ReferenciaDiagnostico]]:
        consulta = (
            select(ReferenciaDiagnostico)
            .where(
                ReferenciaDiagnostico.dia_id.in_(dia_ids),
                ReferenciaDiagnostico.ref_estado == EstadoRegistro.ACTIVO,
            )
            .order_by(ReferenciaDiagnostico.ref_id)
        )
        resultado: dict[int, list[ReferenciaDiagnostico]] = {i: [] for i in dia_ids}
        for ref in (await self.s.execute(consulta)).scalars():
            resultado[ref.dia_id].append(ref)
        return resultado

    async def agregar_referencias(self, referencias: list[ReferenciaDiagnostico]) -> None:
        self.s.add_all(referencias)
        await self.s.flush()

    async def pendientes_antiguos(self, antes_de: datetime) -> list[DiagnosticoIA]:
        consulta = select(DiagnosticoIA).where(
            DiagnosticoIA.dia_estado_solicitud == EstadoSolicitudIA.PENDIENTE,
            DiagnosticoIA.dia_fecha_creacion < antes_de,
        )
        return list((await self.s.execute(consulta)).scalars())

    async def final_del_ticket(self, tkt_id: int) -> DiagnosticoFinal | None:
        consulta = select(DiagnosticoFinal).where(
            DiagnosticoFinal.tkt_id == tkt_id, DiagnosticoFinal.dfi_estado == EstadoRegistro.ACTIVO
        )
        return (await self.s.execute(consulta)).scalar()

    async def agregar_final(self, final: DiagnosticoFinal) -> DiagnosticoFinal:
        self.s.add(final)
        await self.s.flush()
        return final
