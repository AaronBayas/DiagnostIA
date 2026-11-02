"""Consulta y operacion de tickets (CU-04, CU-10; RN-12, RN-13, RN-22, RN-26)."""

import itertools
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import TAMANO_PAGINA
from app.core.errores import NoEncontradoError, PermisoError, ReglaNegocioError
from app.domain.enums import (
    CanalNotificacion,
    EstadoOrdenTrabajo,
    EstadoReparacion,
    TipoNotificacionCliente,
    TipoNotificacionUsuario,
)
from app.domain.estado_ticket import (
    ESTADOS_CON_IA,
    ESTADOS_CON_ORDEN,
    ESTADOS_FINALES,
    ORDEN_ETAPAS,
    evaluar_avance,
)
from app.domain.valores import enmascarar_ip
from app.models import HistorialEstado, Ticket
from app.repositories.catalogos import CatalogosRepositorio
from app.repositories.confirmaciones import ConfirmacionesRepositorio
from app.repositories.diagnosticos import DiagnosticosRepositorio
from app.repositories.ordenes import OrdenesRepositorio
from app.repositories.tickets import (
    FechasEstimadasRepositorio,
    FiltroTickets,
    HistorialRepositorio,
    ImagenesRepositorio,
    TicketsRepositorio,
)
from app.schemas.comun import Pagina
from app.schemas.tickets import (
    CancelacionSalida,
    ClienteDetalle,
    ConfirmacionDetalle,
    EquipoDetalle,
    EtapaSalida,
    FechasEstimadasEntrada,
    Permiso,
    PermisosTicket,
    TicketDetalle,
    TicketFila,
)
from app.services.avisos import AvisosServicio
from app.services.contexto import Actor
from app.services.mapeo import foto_salida, ticket_fila, usuario_resumen

LIMITE_BUSQUEDA_RAPIDA = 8


class TicketsServicio:
    def __init__(self, sesion: AsyncSession, avisos: AvisosServicio) -> None:
        self.s = sesion
        self.avisos = avisos
        self.tickets = TicketsRepositorio(sesion)
        self.historial = HistorialRepositorio(sesion)
        self.fechas = FechasEstimadasRepositorio(sesion)
        self.ordenes = OrdenesRepositorio(sesion)
        self.diagnosticos = DiagnosticosRepositorio(sesion)

    # ----- Acceso -----

    async def obtener(self, codigo: str, actor: Actor) -> Ticket:
        """El tecnico solo ve y opera sus propios tickets (RNF-03); el administrador ve todos."""
        ticket = await self.tickets.por_codigo(codigo)
        if ticket is None:
            raise NoEncontradoError("No encontramos ese ticket.")
        if not actor.es_admin and ticket.usr_id_tecnico != actor.id:
            raise PermisoError("Este ticket está asignado a otro técnico.", "TICKET_AJENO")
        return ticket

    @staticmethod
    def exigir_responsable(ticket: Ticket, actor: Actor) -> None:
        if ticket.usr_id_tecnico != actor.id:
            raise PermisoError("Solo el técnico responsable puede modificar este ticket.", "TICKET_AJENO")

    # ----- Listados -----

    async def listar(
        self, filtro: FiltroTickets, pagina: int, tamano: int = TAMANO_PAGINA
    ) -> Pagina[TicketFila]:
        pagina = max(1, pagina)
        filas = await self.tickets.listar(filtro, tamano, (pagina - 1) * tamano)
        total = await self.tickets.contar(filtro)
        return Pagina[TicketFila](
            elementos=[ticket_fila(t) for t in filas], total=total, pagina=pagina, tamano=tamano
        )

    async def buscar_rapido(self, texto: str, actor: Actor) -> list[TicketFila]:
        if len(texto.strip()) < 3:
            return []
        filtro = FiltroTickets(texto=texto, tecnico_id=actor.id)
        return [ticket_fila(t) for t in await self.tickets.listar(filtro, LIMITE_BUSQUEDA_RAPIDA)]

    # ----- Detalle -----

    async def etapas(self, ticket: Ticket) -> list[EtapaSalida]:
        reales: dict[EstadoReparacion, datetime] = {}
        for h in await self.historial.del_ticket(ticket.tkt_id):
            reales[h.het_estado_reparacion] = h.het_fecha_cambio
        estimadas = {
            f.fes_estado_reparacion: f.fes_fecha_estimada for f in await self.fechas.del_ticket(ticket.tkt_id)
        }
        etapas = [
            EtapaSalida(estado=e, fecha_real=reales.get(e), fecha_estimada=estimadas.get(e))
            for e in ORDEN_ETAPAS
        ]
        if EstadoReparacion.CANCELADO in reales:
            etapas.append(
                EtapaSalida(
                    estado=EstadoReparacion.CANCELADO,
                    fecha_real=reales[EstadoReparacion.CANCELADO],
                    fecha_estimada=None,
                )
            )
        return etapas

    async def cancelacion(self, ticket: Ticket) -> CancelacionSalida | None:
        if ticket.tkt_estado_reparacion != EstadoReparacion.CANCELADO:
            return None
        rechazada = next(
            (
                o
                for o in reversed(await self.ordenes.del_ticket(ticket.tkt_id))
                if o.ort_estado_orden == EstadoOrdenTrabajo.RECHAZADA
            ),
            None,
        )
        if rechazada is None or rechazada.ort_fecha_respuesta is None:
            return None
        return CancelacionSalida(
            version=rechazada.ort_version,
            fecha=rechazada.ort_fecha_respuesta,
            costo_revision=rechazada.ort_costo_revision,
        )

    async def permisos(self, ticket: Ticket, actor: Actor) -> PermisosTicket:
        estado = ticket.tkt_estado_reparacion
        ultima = await self.ordenes.ultima_enviada(ticket.tkt_id)
        tiene_final = await self.diagnosticos.final_del_ticket(ticket.tkt_id) is not None
        propio = ticket.usr_id_tecnico == actor.id and not actor.es_admin
        avance = evaluar_avance(estado, ultima.ort_estado_orden if ultima else None, tiene_final)
        sin_permiso = Permiso(permitido=False, motivo="Solo el técnico responsable puede hacerlo.")
        final = estado in ESTADOS_FINALES
        return PermisosTicket(
            avanzar=Permiso(permitido=avance.permitido, motivo=avance.motivo) if propio else sin_permiso,
            siguiente_estado=avance.siguiente,
            solicitar_ia=(
                Permiso(
                    permitido=estado in ESTADOS_CON_IA,
                    motivo=None
                    if estado in ESTADOS_CON_IA
                    else "El análisis de IA está disponible solo en Recibido o Diagnóstico.",
                )
                if propio
                else sin_permiso
            ),
            editar_diagnostico=Permiso(
                permitido=propio and not final,
                motivo=None if propio and not final else "El diagnóstico ya no se puede editar.",
            ),
            crear_orden=self._permiso_orden(estado, tiene_final) if propio else sin_permiso,
            editar_fechas=Permiso(permitido=propio and not final),
            reasignar=Permiso(permitido=actor.es_admin and not final),
        )

    @staticmethod
    def _permiso_orden(estado: EstadoReparacion, tiene_final: bool) -> Permiso:
        if estado not in ESTADOS_CON_ORDEN:
            return Permiso(
                permitido=False, motivo="La orden de trabajo se crea solo en Diagnóstico o En reparación."
            )
        if not tiene_final:
            return Permiso(permitido=False, motivo="Registra el diagnóstico final")
        return Permiso(permitido=True)

    async def detalle(self, codigo: str, actor: Actor) -> TicketDetalle:
        ticket = await self.obtener(codigo, actor)
        cliente, dispositivo = ticket.cliente, ticket.dispositivo
        ultima = await self.ordenes.ultima_enviada(ticket.tkt_id)
        imagenes = await ImagenesRepositorio(self.s).del_ticket(ticket.tkt_id)
        return TicketDetalle(
            codigo=ticket.tkt_codigo_seguimiento,
            estado=ticket.tkt_estado_reparacion,
            fecha_ingreso=ticket.tkt_fecha_creacion,
            cliente=ClienteDetalle(
                id=cliente.cli_id,
                nombre_completo=cliente.cli_nombre_completo,
                telefono=cliente.cli_telefono,
                correo=cliente.cli_correo,
                identificacion=cliente.cli_identificacion,
            ),
            equipo=EquipoDetalle(
                tipo=dispositivo.tipo.tdi_nombre,
                marca=dispositivo.marca.mar_nombre,
                modelo=dispositivo.dis_modelo,
                color=dispositivo.dis_color,
                serial=dispositivo.dis_numero_serie,
            ),
            sintomas=ticket.tkt_sintomas_reportados,
            condicion=ticket.tkt_condicion_recepcion,
            accesorios=ticket.tkt_accesorios_recibidos,
            danio_reportado=ticket.tkt_danio_reportado,
            tecnico=usuario_resumen(ticket.tecnico),
            tipo_id=dispositivo.tdi_id,
            etapas=await self.etapas(ticket),
            fotos=[foto_salida(ticket.tkt_codigo_seguimiento, i) for i in imagenes],
            confirmacion=await self._confirmacion(ticket),
            cancelacion=await self.cancelacion(ticket),
            tiene_diagnostico_final=await self.diagnosticos.final_del_ticket(ticket.tkt_id) is not None,
            estado_ultima_orden=ultima.ort_estado_orden if ultima else None,
            permisos=await self.permisos(ticket, actor),
        )

    async def _confirmacion(self, ticket: Ticket) -> ConfirmacionDetalle | None:
        fila = await ConfirmacionesRepositorio(self.s).por_ticket(ticket.tkt_id)
        if fila is None:
            return None
        terminos = await CatalogosRepositorio(self.s).terminos(fila.tyc_id)
        return ConfirmacionDetalle(
            fecha_aceptacion=fila.cin_fecha_aceptacion,
            terminos_version=terminos.tyc_version if terminos else None,
            ip_parcial=enmascarar_ip(str(fila.cin_ip_aceptacion) if fila.cin_ip_aceptacion else None),
        )

    # ----- Operaciones del tecnico -----

    async def avanzar_estado(self, codigo: str, nota: str | None, actor: Actor) -> Ticket:
        ticket = await self.obtener(codigo, actor)
        self.exigir_responsable(ticket, actor)
        permisos = await self.permisos(ticket, actor)
        if not permisos.avanzar.permitido or permisos.siguiente_estado is None:
            raise ReglaNegocioError(
                permisos.avanzar.motivo or "No se puede avanzar el estado.", "AVANCE_NO_PERMITIDO"
            )
        historial = await self.historial.registrar(ticket.tkt_id, permisos.siguiente_estado, actor.id, nota)
        await self._avisar_cambio(ticket, historial)
        return ticket

    async def _avisar_cambio(self, ticket: Ticket, historial: HistorialEstado) -> None:
        await self.avisos.encolar(
            ticket, TipoNotificacionCliente.CAMBIO_ESTADO, (CanalNotificacion.WHATSAPP,), historial
        )
        if historial.het_estado_reparacion == EstadoReparacion.LISTO:
            await self.avisos.encolar(
                ticket,
                TipoNotificacionCliente.AVISO_FINALIZACION,
                (CanalNotificacion.WHATSAPP, CanalNotificacion.CORREO),
            )
            await self.avisos.avisar_administradores(ticket.tkt_id, TipoNotificacionUsuario.TICKET_FINALIZADO)

    async def guardar_fechas(
        self, codigo: str, entrada: FechasEstimadasEntrada, actor: Actor
    ) -> list[EtapaSalida]:
        ticket = await self.obtener(codigo, actor)
        self.exigir_responsable(ticket, actor)
        if ticket.tkt_estado_reparacion in ESTADOS_FINALES:
            raise ReglaNegocioError("El ticket ya terminó; las fechas no se editan.", "TICKET_FINALIZADO")
        fechas = {EstadoReparacion(k): v for k, v in entrada.model_dump().items()}
        orden = [fechas[e] for e in ORDEN_ETAPAS[1:]]
        if any(a >= b for a, b in itertools.pairwise(orden)) or orden[0] <= ticket.tkt_fecha_creacion:
            raise ReglaNegocioError(
                "Las fechas deben ser crecientes y posteriores a la recepción.",
                "FECHAS_NO_CRECIENTES",
                "fechas",
            )
        await self.fechas.guardar(ticket.tkt_id, fechas, actor.id)
        return await self.etapas(ticket)
