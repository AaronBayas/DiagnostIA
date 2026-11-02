"""Portal publico del cliente y aceptacion del ingreso (CU-09, CU-11, HU-14; RN-18, RN-23)."""

from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import (
    HORARIO_ATENCION,
    MAX_INTENTOS_PORTAL,
    MINUTOS_BLOQUEO_PORTAL,
    MINUTOS_VENTANA_PORTAL,
)
from app.core.errores import DemasiadosIntentosError, NoAutenticadoError, NoEncontradoError, ReglaNegocioError
from app.core.reloj import ahora
from app.core.seguridad import hash_token
from app.domain.enums import EstadoConfirmacion, EstadoOrdenTrabajo, EstadoReparacion, TipoNotificacionUsuario
from app.domain.valores import enmascarar_serial, enmascarar_telefono, total_linea
from app.models import ConfirmacionIngreso, OrdenTrabajo, Ticket
from app.repositories.catalogos import CatalogosRepositorio
from app.repositories.confirmaciones import ConfirmacionesRepositorio
from app.repositories.ordenes import OrdenesRepositorio
from app.repositories.publico import IntentosRepositorio
from app.repositories.tickets import HistorialRepositorio, TicketsRepositorio
from app.repositories.usuarios import UsuariosRepositorio
from app.schemas.paneles import (
    CancelacionPublica,
    ConfiguracionPublica,
    ConfirmacionPublicaSalida,
    EquipoPublico,
    LineaPublica,
    OrdenHistorialPublica,
    OrdenPendientePublica,
    OrdenPublica,
    SeguimientoSalida,
    TerminosSalida,
)
from app.schemas.tickets import FormularioIngreso
from app.services.avisos import AvisosServicio
from app.services.mapeo import total_de
from app.services.tickets import TicketsServicio

MENSAJE_GENERICO = "No encontramos una reparación con esos datos. Revisa el código y los 4 dígitos."


class PublicoServicio:
    def __init__(self, sesion: AsyncSession, avisos: AvisosServicio) -> None:
        self.s = sesion
        self.avisos = avisos
        self.catalogos = CatalogosRepositorio(sesion)
        self.tickets = TicketsRepositorio(sesion)
        self.ordenes = OrdenesRepositorio(sesion)
        self.intentos = IntentosRepositorio(sesion)

    async def configuracion(self) -> ConfiguracionPublica:
        cfg = await self.catalogos.configuracion()
        return ConfiguracionPublica(
            negocio=cfg.cfg_nombre_negocio,
            telefono=cfg.cfg_telefono_contacto,
            whatsapp=cfg.cfg_telefono_whatsapp,
            correo=cfg.cfg_correo_contacto,
            direccion=cfg.cfg_direccion,
            horario=HORARIO_ATENCION[0].upper() + HORARIO_ATENCION[1:],
            costo_revision=cfg.cfg_costo_revision,
        )

    async def terminos(self) -> TerminosSalida:
        t = await self.catalogos.terminos_vigentes()
        return TerminosSalida(
            version=t.tyc_version, fecha_vigencia=t.tyc_fecha_vigencia, contenido=t.tyc_contenido
        )

    # ----- Consulta con limite de intentos -----

    async def _segundos_bloqueo(self, ip: str, codigo: str) -> int:
        momento = ahora()
        desde = momento - timedelta(minutes=MINUTOS_VENTANA_PORTAL)
        peor = 0
        for fallos in (
            await self.intentos.fallos_desde(desde, ip=ip),
            await self.intentos.fallos_desde(desde, codigo=codigo),
        ):
            if len(fallos) >= MAX_INTENTOS_PORTAL:
                hasta = fallos[-MAX_INTENTOS_PORTAL] + timedelta(minutes=MINUTOS_BLOQUEO_PORTAL)
                peor = max(peor, int((hasta - momento).total_seconds()) + 1)
        return peor

    async def _numero_intento(self, ip: str, codigo: str) -> int:
        desde = ahora() - timedelta(minutes=MINUTOS_VENTANA_PORTAL)
        por_ip = await self.intentos.fallos_desde(desde, ip=ip)
        por_codigo = await self.intentos.fallos_desde(desde, codigo=codigo)
        return max(len(por_ip), len(por_codigo))

    async def consultar(self, codigo: str, ultimos4: str, ip: str) -> Ticket:
        """RN-23: codigo + 4 ultimos digitos; 5 fallos en 15 min por IP o por codigo bloquean 15 min."""
        codigo = codigo.strip().upper()
        bloqueo = await self._segundos_bloqueo(ip, codigo)
        if bloqueo > 0:
            raise DemasiadosIntentosError(
                "Demasiados intentos. Espera para volver a consultar.", bloqueo, "PORTAL_BLOQUEADO"
            )
        ticket = await self.tickets.por_codigo(codigo)
        exito = ticket is not None and ticket.cliente.cli_telefono.endswith(ultimos4)
        await self.intentos.registrar(codigo, ip, exito)
        if exito:
            assert ticket is not None
            return ticket
        bloqueo = await self._segundos_bloqueo(ip, codigo)
        if bloqueo > 0:
            raise DemasiadosIntentosError(
                "Demasiados intentos. Espera para volver a consultar.",
                bloqueo,
                "PORTAL_BLOQUEADO",
                confirmar=True,
            )
        intento = await self._numero_intento(ip, codigo)
        raise NoAutenticadoError(
            MENSAJE_GENERICO,
            "CONSULTA_INVALIDA",
            confirmar=True,
            extra={"intento": intento, "maximo": MAX_INTENTOS_PORTAL},
        )

    # ----- Seguimiento -----

    async def _ticket(self, tkt_id: int) -> Ticket:
        ticket = await self.tickets.por_id(tkt_id)
        if ticket is None:
            raise NoAutenticadoError("Tu sesión terminó. Consulta de nuevo.", "SESION_PUBLICA")
        return ticket

    async def seguimiento(self, tkt_id: int, tickets: TicketsServicio) -> SeguimientoSalida:
        ticket = await self._ticket(tkt_id)
        versiones = [
            o
            for o in await self.ordenes.del_ticket(tkt_id)
            if o.ort_estado_orden != EstadoOrdenTrabajo.BORRADOR
        ]
        aceptada = next(
            (o for o in reversed(versiones) if o.ort_estado_orden == EstadoOrdenTrabajo.ACEPTADA), None
        )
        cancelacion = await tickets.cancelacion(ticket)
        d = ticket.dispositivo
        return SeguimientoSalida(
            codigo=ticket.tkt_codigo_seguimiento,
            nombre_cliente=ticket.cliente.cli_nombre_completo.split()[0],
            estado=ticket.tkt_estado_reparacion,
            equipo=EquipoPublico(
                tipo=d.tipo.tdi_nombre,
                marca=d.marca.mar_nombre,
                modelo=d.dis_modelo,
                color=d.dis_color,
                serial=enmascarar_serial(d.dis_numero_serie),
                fecha_ingreso=ticket.tkt_fecha_creacion,
            ),
            etapas=await tickets.etapas(ticket),
            orden_pendiente=self._pendiente(versiones),
            historial_ordenes=[
                OrdenHistorialPublica(
                    version=o.ort_version,
                    fecha=o.ort_fecha_envio,
                    total=total_de(o),
                    estado=o.ort_estado_orden,
                )
                for o in reversed(versiones)
            ],
            version_aceptada=aceptada.ort_version if aceptada else None,
            cancelacion=CancelacionPublica(**cancelacion.model_dump()) if cancelacion else None,
            consultado=ahora(),
            danio_reportado=versiones[-1].ort_danio_reportado if versiones else ticket.tkt_danio_reportado,
            danio_encontrado=versiones[-1].ort_danio_encontrado if versiones else None,
        )

    def _pendiente(self, versiones: list[OrdenTrabajo]) -> OrdenPendientePublica | None:
        pendiente = next((o for o in versiones if o.ort_estado_orden == EstadoOrdenTrabajo.ENVIADA), None)
        if pendiente is None:
            return None
        anteriores = [o for o in versiones if o.ort_version < pendiente.ort_version]
        anterior = anteriores[-1] if anteriores else None
        base = orden_publica(pendiente, diferencias_con=anterior)
        return OrdenPendientePublica(
            **base.model_dump(), anterior=orden_publica(anterior) if anterior else None
        )

    # ----- Respuesta del cliente (una transaccion) -----

    async def responder(self, tkt_id: int, version: int, decision: str) -> SeguimientoSalida | None:
        ticket = await self._ticket(tkt_id)
        orden = await self.ordenes.por_version(tkt_id, version)
        if orden is not None:
            orden = await self.ordenes.por_id(orden.ort_id, bloquear=True)
        if orden is None or orden.ort_estado_orden != EstadoOrdenTrabajo.ENVIADA:
            raise ReglaNegocioError(
                "Esta orden ya no espera tu respuesta. Actualiza la página.", "ORDEN_NO_PENDIENTE"
            )
        orden.ort_estado_orden = EstadoOrdenTrabajo(decision)
        orden.ort_fecha_respuesta = ahora()
        await self.s.flush()
        if orden.ort_estado_orden == EstadoOrdenTrabajo.ACEPTADA:
            await self.avisos.avisar_usuario(
                ticket.usr_id_tecnico, tkt_id, TipoNotificacionUsuario.ORDEN_TRABAJO_ACEPTADA
            )
            return None
        await HistorialRepositorio(self.s).registrar(
            tkt_id, EstadoReparacion.CANCELADO, None, f"Rechazo de la orden versión {version}"
        )
        await self.avisos.avisar_usuario(
            ticket.usr_id_tecnico, tkt_id, TipoNotificacionUsuario.ORDEN_TRABAJO_RECHAZADA
        )
        await self.avisos.avisar_administradores(tkt_id, TipoNotificacionUsuario.TICKET_CANCELADO)
        return None

    async def orden_aceptada(self, tkt_id: int, version: int) -> tuple[OrdenTrabajo, Ticket]:
        ticket = await self._ticket(tkt_id)
        orden = await self.ordenes.por_version(tkt_id, version)
        if orden is None or orden.ort_estado_orden != EstadoOrdenTrabajo.ACEPTADA:
            raise NoEncontradoError("El PDF está disponible para la orden aceptada.")
        return orden, ticket

    # ----- Confirmacion de ingreso desde el correo -----

    async def _confirmacion(self, token: str, bloquear: bool = False) -> ConfirmacionIngreso:
        confirmacion = await ConfirmacionesRepositorio(self.s).por_hash(hash_token(token), bloquear)
        if confirmacion is None:
            raise NoEncontradoError(
                "Este enlace no es válido o fue reemplazado por uno nuevo.", "ENLACE_INVALIDO"
            )
        if (
            confirmacion.cin_estado_confirmacion == EstadoConfirmacion.PENDIENTE
            and confirmacion.cin_fecha_expiracion <= ahora()
        ):
            confirmacion.cin_estado_confirmacion = EstadoConfirmacion.EXPIRADA
        return confirmacion

    async def ver_confirmacion(self, token: str) -> ConfirmacionPublicaSalida:
        confirmacion = await self._confirmacion(token)
        taller = await self.configuracion()
        if confirmacion.cin_estado_confirmacion != EstadoConfirmacion.PENDIENTE:
            return ConfirmacionPublicaSalida(
                estado=confirmacion.cin_estado_confirmacion.value,
                cliente=None,
                telefono=None,
                correo=None,
                equipo=None,
                sintomas=None,
                condicion=None,
                accesorios=None,
                tecnico=None,
                fecha=None,
                fecha_expiracion=None,
                terminos=None,
                taller=taller,
            )
        f = FormularioIngreso.model_validate(confirmacion.cin_datos_formulario)
        terminos = await self.catalogos.terminos(confirmacion.tyc_id)
        return ConfirmacionPublicaSalida(
            estado="PENDIENTE",
            cliente=f.cliente.nombre_completo,
            telefono=enmascarar_telefono(f.cliente.telefono),
            correo=f.cliente.correo,
            equipo=await self._equipo_formulario(f),
            sintomas=f.recepcion.sintomas,
            condicion=f.recepcion.condicion,
            accesorios=f.recepcion.accesorios,
            danio=await self._danio_formulario(f),
            tecnico=await self._nombre_tecnico(f.recepcion.tecnico_id),
            fecha=confirmacion.cin_fecha_envio,
            fecha_expiracion=confirmacion.cin_fecha_expiracion,
            terminos=TerminosSalida(
                version=terminos.tyc_version,
                fecha_vigencia=terminos.tyc_fecha_vigencia,
                contenido=terminos.tyc_contenido,
            )
            if terminos
            else None,
            taller=taller,
        )

    async def _equipo_formulario(self, f: FormularioIngreso) -> dict[str, str | None]:
        tipo = await self.catalogos.tipo(f.equipo.tipo_id)
        marca = await self.catalogos.marca(f.equipo.marca_id) if f.equipo.marca_id else None
        return {
            "tipo": tipo.tdi_nombre if tipo else None,
            "marca": marca.mar_nombre if marca else f.equipo.marca_nueva,
            "modelo": f.equipo.modelo,
            "color": f.equipo.color,
            "serial": f.equipo.numero_serie,
        }

    async def _danio_formulario(self, f: FormularioIngreso) -> str | None:
        if f.recepcion.danio_id is not None:
            danio = await self.catalogos.danio(f.recepcion.danio_id)
            if danio is not None:
                return danio.cda_nombre
        return f.recepcion.danio_otro

    async def _nombre_tecnico(self, usr_id: int) -> str | None:
        tecnico = await UsuariosRepositorio(self.s).por_id(usr_id)
        return tecnico.nombre_corto if tecnico else None

    async def aceptar_ingreso(self, token: str, ip: str) -> None:
        confirmacion = await self._confirmacion(token, bloquear=True)
        estado = confirmacion.cin_estado_confirmacion
        if estado != EstadoConfirmacion.PENDIENTE:
            mensajes = {
                EstadoConfirmacion.ACEPTADA: "Ya aceptaste este ingreso.",
                EstadoConfirmacion.EXPIRADA: "Este enlace venció. Pide al técnico que te lo envíe de nuevo.",
                EstadoConfirmacion.ANULADA: "Este enlace fue anulado por el técnico.",
            }
            raise ReglaNegocioError(mensajes[estado], f"CONFIRMACION_{estado.value}", confirmar=True)
        confirmacion.cin_estado_confirmacion = EstadoConfirmacion.ACEPTADA
        confirmacion.cin_fecha_aceptacion = ahora()
        confirmacion.cin_ip_aceptacion = ip


def orden_publica(orden: OrdenTrabajo, diferencias_con: OrdenTrabajo | None = None) -> OrdenPublica:
    lineas = [
        LineaPublica(
            descripcion=linea.odt_descripcion,
            cantidad=linea.odt_cantidad,
            precio_unitario=linea.odt_precio_unitario,
            importe=total_linea(linea.odt_cantidad, linea.odt_precio_unitario),
        )
        for linea in orden.lineas
    ]
    if diferencias_con is not None:
        lineas = marcar_diferencias(lineas, orden_publica(diferencias_con).lineas)
    return OrdenPublica(
        version=orden.ort_version,
        numero=orden.ort_numero,
        estado=orden.ort_estado_orden,
        fecha_envio=orden.ort_fecha_envio,
        fecha_respuesta=orden.ort_fecha_respuesta,
        total=total_de(orden),
        costo_revision=orden.ort_costo_revision,
        lineas=lineas,
        danio_reportado=orden.ort_danio_reportado,
        danio_encontrado=orden.ort_danio_encontrado,
    )


def marcar_diferencias(actuales: list[LineaPublica], anteriores: list[LineaPublica]) -> list[LineaPublica]:
    """RF-30: lineas nuevas, modificadas (con el valor de antes) y eliminadas, emparejadas por descripcion."""
    previas = {linea.descripcion.lower(): linea for linea in anteriores}
    resultado = []
    for linea in actuales:
        previa = previas.pop(linea.descripcion.lower(), None)
        if previa is None:
            linea.cambio = "NUEVA"
        elif (previa.cantidad, previa.precio_unitario) != (linea.cantidad, linea.precio_unitario):
            linea.cambio = "MODIFICADA"
            linea.antes = f"{previa.cantidad.normalize():f} × ${previa.precio_unitario:.2f}".replace(".", ",")
        resultado.append(linea)
    for eliminada in previas.values():
        eliminada.cambio = "ELIMINADA"
        resultado.append(eliminada)
    return resultado


__all__ = ["PublicoServicio", "datetime", "marcar_diferencias", "orden_publica"]
