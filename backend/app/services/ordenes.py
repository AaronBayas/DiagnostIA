"""Orden de trabajo versionada (CU-08; RN-14 a RN-17)."""

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.messaging.plantillas import items_terminos
from app.core.errores import NoEncontradoError, ReglaNegocioError
from app.core.reloj import ahora, formatear_fecha_hora
from app.domain.enums import CanalNotificacion, EstadoOrdenTrabajo, TipoItemOrden, TipoNotificacionCliente
from app.domain.estado_ticket import ESTADOS_CON_ORDEN
from app.domain.valores import formatear_dinero, total_linea
from app.models import LineaOrdenTrabajo, OrdenTrabajo, Ticket
from app.repositories.catalogos import CatalogosRepositorio
from app.repositories.diagnosticos import DiagnosticosRepositorio
from app.repositories.notificaciones import NotificacionesClienteRepositorio
from app.repositories.ordenes import OrdenesRepositorio
from app.repositories.tickets import TicketsRepositorio
from app.schemas.tickets import EnvioOrdenSalida, LineaEntrada, OrdenSalida
from app.services.avisos import AvisosServicio
from app.services.contexto import Actor
from app.services.mapeo import notificacion_cliente_salida, orden_salida, total_de
from app.services.tickets import TicketsServicio

NOMBRES_ITEM = {
    TipoItemOrden.MANO_OBRA: "Mano de obra",
    TipoItemOrden.REPUESTO: "Repuesto",
    TipoItemOrden.OTRO: "Otro",
}
NOMBRES_ORDEN = {
    EstadoOrdenTrabajo.BORRADOR: "Borrador",
    EstadoOrdenTrabajo.ENVIADA: "Enviada",
    EstadoOrdenTrabajo.ACEPTADA: "Aceptada",
    EstadoOrdenTrabajo.RECHAZADA: "Rechazada",
    EstadoOrdenTrabajo.REEMPLAZADA: "Reemplazada",
}


class OrdenesServicio:
    def __init__(self, sesion: AsyncSession, tickets: TicketsServicio, avisos: AvisosServicio) -> None:
        self.s = sesion
        self.tickets = tickets
        self.avisos = avisos
        self.repo = OrdenesRepositorio(sesion)

    async def listar(self, codigo: str, actor: Actor) -> list[OrdenSalida]:
        ticket = await self.tickets.obtener(codigo, actor)
        return [orden_salida(o) for o in await self.repo.del_ticket(ticket.tkt_id)]

    async def _validar_estado(self, ticket: Ticket) -> None:
        if ticket.tkt_estado_reparacion not in ESTADOS_CON_ORDEN:
            raise ReglaNegocioError(
                "La orden de trabajo se crea solo en Diagnóstico o En reparación.", "ORDEN_ESTADO_TICKET"
            )
        if await DiagnosticosRepositorio(self.s).final_del_ticket(ticket.tkt_id) is None:
            raise ReglaNegocioError(
                "Registra el diagnóstico final antes de la orden.", "SIN_DIAGNOSTICO_FINAL"
            )

    async def crear_version(self, codigo: str, copiar_vigente: bool, actor: Actor) -> OrdenSalida:
        ticket = await self.tickets.obtener(codigo, actor)
        TicketsServicio.exigir_responsable(ticket, actor)
        await self._validar_estado(ticket)
        versiones = await self.repo.del_ticket(ticket.tkt_id)
        if any(o.ort_estado_orden == EstadoOrdenTrabajo.BORRADOR for o in versiones):
            raise ReglaNegocioError("Ya hay una versión en borrador; edítala.", "ORDEN_BORRADOR_EXISTE")
        orden = await self.repo.agregar(
            OrdenTrabajo(
                tkt_id=ticket.tkt_id,
                ort_version=await self.repo.siguiente_version(ticket.tkt_id),
                usr_id=actor.id,
                ort_nombre_cliente=ticket.cliente.cli_nombre_completo,
                ort_identificacion_cliente=ticket.cliente.cli_identificacion,
                ort_danio_reportado=ticket.tkt_danio_reportado,
            )
        )
        if copiar_vigente and versiones:
            vigente = versiones[-1]
            orden.ort_danio_encontrado = vigente.ort_danio_encontrado
            await self.repo.reemplazar_lineas(orden.ort_id, [_copiar(linea) for linea in vigente.lineas])
        return orden_salida(await self.repo.recargar(orden))

    async def guardar_danio(self, ort_id: int, danio_encontrado: str | None, actor: Actor) -> OrdenSalida:
        """Danio de la orden: vacio si se confirmo el reportado al ingreso; texto si se encontro otro.
        Solo en borrador: una version enviada no cambia (DG021)."""
        orden, _ = await self._orden_propia(ort_id, actor, bloquear=True)
        if orden.ort_estado_orden != EstadoOrdenTrabajo.BORRADOR:
            raise ReglaNegocioError("Esta versión ya fue enviada; crea una nueva versión.", "ORDEN_BLOQUEADA")
        orden.ort_danio_encontrado = danio_encontrado
        await self.s.flush()
        return orden_salida(await self.repo.recargar(orden))

    async def _orden_propia(
        self, ort_id: int, actor: Actor, bloquear: bool = False
    ) -> tuple[OrdenTrabajo, Ticket]:
        orden = await self.repo.por_id(ort_id, bloquear)
        if orden is None:
            raise NoEncontradoError("No encontramos esa orden de trabajo.")
        ticket = await TicketsRepositorio(self.s).por_id(orden.tkt_id)
        assert ticket is not None
        TicketsServicio.exigir_responsable(ticket, actor)
        return orden, ticket

    async def reemplazar_lineas(self, ort_id: int, lineas: list[LineaEntrada], actor: Actor) -> OrdenSalida:
        orden, _ = await self._orden_propia(ort_id, actor, bloquear=True)
        if orden.ort_estado_orden != EstadoOrdenTrabajo.BORRADOR:
            raise ReglaNegocioError("Esta versión ya fue enviada; crea una nueva versión.", "ORDEN_BLOQUEADA")
        nuevas = [
            LineaOrdenTrabajo(
                odt_tipo_item=linea.tipo,
                odt_descripcion=linea.descripcion,
                odt_cantidad=linea.cantidad,
                odt_precio_unitario=linea.precio_unitario,
            )
            for linea in lineas
        ]
        await self.repo.reemplazar_lineas(orden.ort_id, nuevas)
        return orden_salida(await self.repo.recargar(orden))

    async def enviar(self, ort_id: int, actor: Actor) -> EnvioOrdenSalida:
        orden, ticket = await self._orden_propia(ort_id, actor, bloquear=True)
        if orden.ort_estado_orden != EstadoOrdenTrabajo.BORRADOR:
            raise ReglaNegocioError("Esta versión ya fue enviada.", "ORDEN_BLOQUEADA")
        await self._validar_estado(ticket)
        if not orden.lineas:
            raise ReglaNegocioError("La orden necesita al menos una línea.", "ORDEN_SIN_LINEAS")
        orden.ort_estado_orden, orden.ort_fecha_envio = EstadoOrdenTrabajo.ENVIADA, ahora()
        await self.s.flush()
        await self.repo.recargar(orden)
        avisos = await self.avisos.encolar(
            ticket,
            TipoNotificacionCliente.ORDEN_TRABAJO_ENVIADA,
            (CanalNotificacion.WHATSAPP, CanalNotificacion.CORREO),
            ort_id=orden.ort_id,
        )
        return EnvioOrdenSalida(
            orden=orden_salida(orden), avisos=[notificacion_cliente_salida(a) for a in avisos]
        )

    async def pdf_personal(self, ort_id: int, actor: Actor) -> tuple[OrdenTrabajo, Ticket]:
        orden = await self.repo.por_id(ort_id)
        if orden is None or orden.ort_estado_orden == EstadoOrdenTrabajo.BORRADOR:
            raise NoEncontradoError("El PDF existe solo para versiones enviadas.")
        ticket = await TicketsRepositorio(self.s).por_id(orden.tkt_id)
        assert ticket is not None
        await self.tickets.obtener(ticket.tkt_codigo_seguimiento, actor)
        return orden, ticket


def _copiar(linea: LineaOrdenTrabajo) -> LineaOrdenTrabajo:
    return LineaOrdenTrabajo(
        odt_tipo_item=linea.odt_tipo_item,
        odt_descripcion=linea.odt_descripcion,
        odt_cantidad=linea.odt_cantidad,
        odt_precio_unitario=linea.odt_precio_unitario,
    )


async def contexto_pdf(sesion: AsyncSession, orden: OrdenTrabajo, ticket: Ticket) -> dict[str, Any]:
    catalogos = CatalogosRepositorio(sesion)
    cfg = await catalogos.configuracion()
    terminos = await catalogos.terminos_vigentes()
    return {
        "negocio": {
            "nombre": cfg.cfg_nombre_negocio,
            "direccion": cfg.cfg_direccion,
            "telefono": cfg.cfg_telefono_contacto,
        },
        "terminos": {
            "version": terminos.tyc_version,
            "contenido": terminos.tyc_contenido,
            "lista": items_terminos(terminos.tyc_contenido),
        },
        "o": {
            "numero": orden.ort_numero,
            "version": orden.ort_version,
            "estado": NOMBRES_ORDEN[orden.ort_estado_orden],
            "cliente": orden.ort_nombre_cliente,
            "identificacion": orden.ort_identificacion_cliente,
            "codigo": ticket.tkt_codigo_seguimiento,
            "equipo": ticket.dispositivo.descripcion,
            "serial": ticket.dispositivo.dis_numero_serie,
            "fecha_envio": formatear_fecha_hora(orden.ort_fecha_envio) if orden.ort_fecha_envio else "",
            "fecha_respuesta": formatear_fecha_hora(orden.ort_fecha_respuesta)
            if orden.ort_fecha_respuesta
            else None,
            "costo_revision": formatear_dinero(orden.ort_costo_revision),
            "total": formatear_dinero(total_de(orden)),
            "danio_reportado": orden.ort_danio_reportado or ticket.tkt_danio_reportado,
            "danio_encontrado": orden.ort_danio_encontrado,
            "lineas": [
                {
                    "tipo": NOMBRES_ITEM[linea.odt_tipo_item],
                    "descripcion": linea.odt_descripcion,
                    "cantidad": f"{linea.odt_cantidad.normalize():f}".replace(".", ","),
                    "precio": formatear_dinero(linea.odt_precio_unitario),
                    "total": formatear_dinero(total_linea(linea.odt_cantidad, linea.odt_precio_unitario)),
                }
                for linea in orden.lineas
            ],
        },
    }


__all__ = ["NotificacionesClienteRepositorio", "OrdenesServicio", "contexto_pdf"]
