"""Paneles del administrador y del tecnico (RF-07 a RF-09, RF-17, RF-33)."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.reloj import a_local, ahora
from app.domain.enums import EstadoReparacion
from app.domain.estado_ticket import ESTADOS_FINALES, ORDEN_ETAPAS
from app.repositories.confirmaciones import ConfirmacionesRepositorio
from app.repositories.notificaciones import NotificacionesUsuarioRepositorio
from app.repositories.supervision import SupervisionRepositorio
from app.repositories.tickets import FiltroTickets, TicketsRepositorio
from app.repositories.usuarios import UsuariosRepositorio
from app.schemas.paneles import (
    CargaTecnico,
    ConfirmacionPendiente,
    ConteoEstado,
    DashboardAdminSalida,
    DashboardTecnicoSalida,
    Indicadores,
    TiempoEstado,
)
from app.schemas.tickets import BandejaSalida
from app.services.contexto import Actor
from app.services.mapeo import notificacion_usuario_salida, ticket_fila, url_foto_usuario

ULTIMOS_TICKETS = 3
ACTIVOS_EN_PANEL = 10
ESTADOS_CON_TIEMPO = (EstadoReparacion.DIAGNOSTICO, EstadoReparacion.EN_REPARACION, EstadoReparacion.PRUEBAS)


class SupervisionServicio:
    def __init__(self, sesion: AsyncSession) -> None:
        self.s = sesion
        self.repo = SupervisionRepositorio(sesion)
        self.tickets = TicketsRepositorio(sesion)
        self.usuarios = UsuariosRepositorio(sesion)

    async def _indicadores(self) -> Indicadores:
        kpi = await self.repo.kpis()
        momento = ahora()
        inicio_mes = a_local(momento).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        inicio_anterior = (inicio_mes - timedelta(days=1)).replace(day=1)
        finalizados_antes = await self.repo.cerrados_entre(
            EstadoReparacion.LISTO, inicio_anterior, inicio_mes
        )
        creados_mes = await self.repo.creados_desde(inicio_mes)
        total_mes = max(creados_mes, kpi["cancelados_mes"]) or 1
        return Indicadores(
            activos=kpi["activos"],
            variacion_semanal=kpi["activos"] - await self.repo.activos_al(momento - timedelta(days=7)),
            finalizados_mes=kpi["finalizados_mes"],
            variacion_mes_anterior=kpi["finalizados_mes"] - finalizados_antes,
            cancelados_mes=kpi["cancelados_mes"],
            porcentaje_cancelados=round(100 * kpi["cancelados_mes"] / total_mes, 1),
        )

    async def _carga(self) -> list[CargaTecnico]:
        tecnicos = [t for t in await self.usuarios.tecnicos() if t.usr_estado == "ACTIVO"]
        ids = [t.usr_id for t in tecnicos]
        activos = await self.usuarios.tickets_activos_por_tecnico(ids)
        especialidades = await self.usuarios.especialidades_por_usuario(ids)
        carga = [
            CargaTecnico(
                id=t.usr_id,
                nombre=t.nombre_completo,
                foto_url=url_foto_usuario(t),
                especialidades=especialidades.get(t.usr_id, []),
                tickets_activos=activos.get(t.usr_id, 0),
            )
            for t in tecnicos
        ]
        return sorted(carga, key=lambda c: (-c.tickets_activos, c.nombre))

    async def dashboard_admin(self) -> DashboardAdminSalida:
        por_estado = await self.tickets.contar_por_estado()
        tiempos = await self.repo.tiempo_promedio_por_estado()
        ultimos = await self.tickets.listar(FiltroTickets(), ULTIMOS_TICKETS)
        return DashboardAdminSalida(
            indicadores=await self._indicadores(),
            por_estado=[
                ConteoEstado(estado=e, total=por_estado[e])
                for e in [*ORDEN_ETAPAS, EstadoReparacion.CANCELADO]
            ],
            carga=await self._carga(),
            tiempos=[TiempoEstado(estado=e, segundos=tiempos.get(e)) for e in ESTADOS_CON_TIEMPO],
            ultimos=[ticket_fila(t) for t in ultimos],
        )

    async def dashboard_tecnico(self, actor: Actor) -> DashboardTecnicoSalida:
        conteo = await self.tickets.contar_por_estado(actor.id)
        activos = await self.tickets.listar(
            FiltroTickets(tecnico_id=actor.id, solo_activos=True), ACTIVOS_EN_PANEL
        )
        confirmaciones = await ConfirmacionesRepositorio(self.s).sin_ticket_del_usuario(actor.id)
        return DashboardTecnicoSalida(
            contadores=[ConteoEstado(estado=e, total=conteo[e]) for e in ORDEN_ETAPAS],
            activos=[ticket_fila(t) for t in activos],
            confirmaciones=[
                ConfirmacionPendiente(
                    id=c.cin_id,
                    correo=c.cin_correo_destino,
                    cliente=str(c.cin_datos_formulario.get("cliente", {}).get("nombre_completo", "")),
                    estado=c.cin_estado_confirmacion,
                    fecha_expiracion=c.cin_fecha_expiracion,
                )
                for c in confirmaciones
            ],
        )

    async def contador_activos(self, actor: Actor) -> int:
        conteo = await self.tickets.contar_por_estado(None if actor.es_admin else actor.id)
        return sum(total for estado, total in conteo.items() if estado not in ESTADOS_FINALES)

    async def bandeja(self, actor: Actor, pagina: int, tamano: int = 20) -> BandejaSalida:
        repo = NotificacionesUsuarioRepositorio(self.s)
        avisos = await repo.del_usuario(actor.id, tamano, (max(1, pagina) - 1) * tamano)
        codigos = {}
        for aviso in avisos:
            if aviso.tkt_id not in codigos:
                ticket = await self.tickets.por_id(aviso.tkt_id)
                codigos[aviso.tkt_id] = ticket.tkt_codigo_seguimiento if ticket else ""
        return BandejaSalida(
            elementos=[notificacion_usuario_salida(a, codigos[a.tkt_id]) for a in avisos],
            sin_leer=await repo.sin_leer(actor.id),
        )

    async def marcar_leidas(self, actor: Actor, nus_id: int | None = None) -> None:
        await NotificacionesUsuarioRepositorio(self.s).marcar_leidas(actor.id, ahora(), nus_id)
