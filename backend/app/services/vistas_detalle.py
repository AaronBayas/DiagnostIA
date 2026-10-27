"""Historial del ticket (linea de tiempo de eventos) y detalle completo para el administrador (RF-26, HU-09)."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.enums import NOMBRES_ESTADO, CanalNotificacion, EstadoValidacion, TipoAnalisisIA
from app.models import Ticket
from app.repositories.diagnosticos import DiagnosticosRepositorio
from app.repositories.notificaciones import NotificacionesClienteRepositorio
from app.repositories.ordenes import OrdenesRepositorio
from app.repositories.tickets import HistorialRepositorio, ImagenesRepositorio, TicketsRepositorio
from app.repositories.usuarios import UsuariosRepositorio
from app.schemas.comun import EventoSalida
from app.schemas.tickets import DetalleCompletoSalida, HistorialSalida
from app.services.contexto import Actor
from app.services.diagnosticos import DiagnosticosServicio
from app.services.mapeo import notificacion_cliente_salida, orden_salida, ticket_fila
from app.services.tickets import TicketsServicio

TIPOS_ANALISIS = {TipoAnalisisIA.IMAGEN: "imágenes", TipoAnalisisIA.RECEPCION: "recepción"}
DECISIONES = {
    EstadoValidacion.APROBADO: "aprobó",
    EstadoValidacion.AJUSTADO: "ajustó",
    EstadoValidacion.RECHAZADO: "rechazó",
}
CANALES = {CanalNotificacion.WHATSAPP: "WhatsApp", CanalNotificacion.CORREO: "correo"}


class HistorialServicio:
    def __init__(self, sesion: AsyncSession) -> None:
        self.s = sesion
        self._nombres: dict[int, str] = {}

    async def _autor(self, usr_id: int | None) -> str | None:
        if usr_id is None:
            return None
        if usr_id not in self._nombres:
            usuario = await UsuariosRepositorio(self.s).por_id(usr_id)
            self._nombres[usr_id] = usuario.nombre_corto if usuario else ""
        return self._nombres[usr_id]

    async def eventos(self, ticket: Ticket) -> list[EventoSalida]:
        eventos = [*await self._estados(ticket), *await self._fotos(ticket), *await self._analisis(ticket)]
        eventos += await self._ordenes(ticket) + await self._avisos(ticket)
        final = await DiagnosticosRepositorio(self.s).final_del_ticket(ticket.tkt_id)
        if final:
            eventos.append(
                EventoSalida(
                    tipo="DIAGNOSTICO_FINAL",
                    descripcion="Registró el diagnóstico final",
                    autor=await self._autor(final.usr_id),
                    fecha=final.dfi_fecha_actualizacion,
                )
            )
        return sorted(eventos, key=lambda e: e.fecha, reverse=True)

    async def _estados(self, ticket: Ticket) -> list[EventoSalida]:
        eventos = []
        for h in await HistorialRepositorio(self.s).del_ticket(ticket.tkt_id):
            nota = f": {h.het_notas}" if h.het_notas else ""
            eventos.append(
                EventoSalida(
                    tipo="ESTADO",
                    descripcion=f"Estado {NOMBRES_ESTADO[h.het_estado_reparacion]}{nota}",
                    autor=await self._autor(h.usr_id),
                    fecha=h.het_fecha_cambio,
                )
            )
        return eventos

    async def _fotos(self, ticket: Ticket) -> list[EventoSalida]:
        imagenes = await ImagenesRepositorio(self.s).del_ticket(ticket.tkt_id)
        if not imagenes:
            return []
        return [
            EventoSalida(
                tipo="FOTOS",
                descripcion=f"Registró {len(imagenes)} foto(s) del equipo",
                autor=await self._autor(imagenes[0].usr_id),
                fecha=imagenes[0].img_fecha_creacion,
            )
        ]

    async def _analisis(self, ticket: Ticket) -> list[EventoSalida]:
        eventos = []
        for d in await DiagnosticosRepositorio(self.s).del_ticket(ticket.tkt_id):
            eventos.append(
                EventoSalida(
                    tipo="IA",
                    descripcion=f"Solicitó análisis por {TIPOS_ANALISIS[d.dia_tipo_analisis]}",
                    autor=await self._autor(d.usr_id_solicita),
                    fecha=d.dia_fecha_creacion,
                )
            )
            if d.dia_fecha_validacion and d.dia_estado_validacion in DECISIONES:
                eventos.append(
                    EventoSalida(
                        tipo="VALIDACION",
                        descripcion=f"{DECISIONES[d.dia_estado_validacion].capitalize()} la sugerencia de la IA",
                        autor=await self._autor(d.usr_id_valida),
                        fecha=d.dia_fecha_validacion,
                    )
                )
        return eventos

    async def _ordenes(self, ticket: Ticket) -> list[EventoSalida]:
        eventos = []
        for o in await OrdenesRepositorio(self.s).del_ticket(ticket.tkt_id):
            autor = await self._autor(o.usr_id)
            eventos.append(
                EventoSalida(
                    tipo="ORDEN",
                    descripcion=f"Creó la orden de trabajo versión {o.ort_version}",
                    autor=autor,
                    fecha=o.ort_fecha_creacion,
                )
            )
            if o.ort_fecha_envio:
                eventos.append(
                    EventoSalida(
                        tipo="ORDEN",
                        descripcion=f"Envió la orden de trabajo versión {o.ort_version}",
                        autor=autor,
                        fecha=o.ort_fecha_envio,
                    )
                )
            if o.ort_fecha_respuesta:
                verbo = "aceptó" if o.ort_estado_orden == "ACEPTADA" else "rechazó"
                eventos.append(
                    EventoSalida(
                        tipo="RESPUESTA",
                        descripcion=f"El cliente {verbo} la versión {o.ort_version}",
                        autor=None,
                        fecha=o.ort_fecha_respuesta,
                    )
                )
        return eventos

    async def _avisos(self, ticket: Ticket) -> list[EventoSalida]:
        return [
            EventoSalida(
                tipo="AVISO",
                descripcion=f"Aviso por {CANALES[a.ncl_canal]}: {a.ncl_tipo.value.replace('_', ' ').lower()} ({a.ncl_estado_envio.value.lower()})",
                autor=None,
                fecha=a.ncl_fecha_envio or a.ncl_fecha_creacion,
            )
            for a in await NotificacionesClienteRepositorio(self.s).del_ticket(ticket.tkt_id)
        ]

    async def historial(self, ticket: Ticket) -> HistorialSalida:
        repo = TicketsRepositorio(self.s)
        mismo_equipo = [t for t in await repo.del_dispositivo(ticket.dis_id) if t.tkt_id != ticket.tkt_id]
        del_cliente = [t for t in await repo.del_cliente(ticket.cli_id) if t.dis_id != ticket.dis_id]
        return HistorialSalida(
            eventos=await self.eventos(ticket),
            ingresos_equipo=[ticket_fila(t) for t in mismo_equipo],
            otros_equipos=[ticket_fila(t) for t in del_cliente],
        )


async def detalle_completo(
    sesion: AsyncSession, tickets: TicketsServicio, codigo: str, actor: Actor
) -> DetalleCompletoSalida:
    ticket = await tickets.obtener(codigo, actor)
    diagnosticos = DiagnosticosServicio(sesion, tickets)
    return DetalleCompletoSalida(
        resumen=await tickets.detalle(codigo, actor),
        diagnosticos_ia=await diagnosticos.listar(codigo, actor),
        diagnostico_final=await diagnosticos.obtener_final(codigo, actor),
        ordenes=[orden_salida(o) for o in await OrdenesRepositorio(sesion).del_ticket(ticket.tkt_id)],
        notificaciones=[
            notificacion_cliente_salida(a)
            for a in await NotificacionesClienteRepositorio(sesion).del_ticket(ticket.tkt_id)
        ],
        historial=await HistorialServicio(sesion).historial(ticket),
    )
