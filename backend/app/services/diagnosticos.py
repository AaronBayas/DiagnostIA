"""Diagnostico asistido por IA y diagnostico final (CU-06, CU-07; RN-19 a RN-21)."""

import asyncio
from datetime import timedelta
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.adapters.ai.puerto import ErrorAnalisisIA, ImagenAnalisis, SolicitudAnalisis
from app.core.config import obtener_configuracion
from app.core.errores import NoEncontradoError, ReglaNegocioError
from app.core.registro import obtener_logger
from app.core.reloj import ahora
from app.domain.enums import (
    EstadoOrdenTrabajo,
    EstadoSolicitudIA,
    EstadoValidacion,
    TipoAnalisisIA,
    TipoReferencia,
)
from app.domain.estado_ticket import ESTADOS_CON_IA, ESTADOS_FINALES
from app.models import DiagnosticoFinal, DiagnosticoIA, ReferenciaDiagnostico, Ticket
from app.repositories.diagnosticos import DiagnosticosRepositorio
from app.repositories.ordenes import OrdenesRepositorio
from app.repositories.tickets import ImagenesRepositorio, TicketsRepositorio
from app.repositories.usuarios import UsuariosRepositorio
from app.schemas.tickets import (
    BaseIASalida,
    DiagnosticoFinalEntrada,
    DiagnosticoFinalSalida,
    DiagnosticoIASalida,
    SolicitudIAEntrada,
)
from app.services.contexto import Actor, Adaptadores
from app.services.mapeo import diagnostico_ia_salida
from app.services.tickets import TicketsServicio

_log = obtener_logger("diagnostico_ia")
MARGEN_PENDIENTE_S = 30


class DiagnosticosServicio:
    def __init__(self, sesion: AsyncSession, tickets: TicketsServicio) -> None:
        self.s = sesion
        self.tickets = tickets
        self.repo = DiagnosticosRepositorio(sesion)

    async def _nombres(self, ids: set[int]) -> dict[int, str]:
        usuarios = UsuariosRepositorio(self.s)
        nombres = {}
        for usr_id in ids:
            usuario = await usuarios.por_id(usr_id)
            nombres[usr_id] = usuario.nombre_corto if usuario else ""
        return nombres

    async def salidas(self, diagnosticos: list[DiagnosticoIA]) -> list[DiagnosticoIASalida]:
        ids = [d.dia_id for d in diagnosticos]
        referencias = await self.repo.referencias(ids)
        imagenes = await self.repo.imagenes(ids)
        usuarios = {d.usr_id_solicita for d in diagnosticos} | {
            d.usr_id_valida for d in diagnosticos if d.usr_id_valida
        }
        nombres = await self._nombres(usuarios)
        return [
            diagnostico_ia_salida(d, referencias[d.dia_id], imagenes[d.dia_id], nombres) for d in diagnosticos
        ]

    async def listar(self, codigo: str, actor: Actor) -> list[DiagnosticoIASalida]:
        ticket = await self.tickets.obtener(codigo, actor)
        return await self.salidas(await self.repo.del_ticket(ticket.tkt_id))

    async def solicitar(self, codigo: str, entrada: SolicitudIAEntrada, actor: Actor) -> DiagnosticoIA:
        ticket = await self.tickets.obtener(codigo, actor)
        TicketsServicio.exigir_responsable(ticket, actor)
        if ticket.tkt_estado_reparacion not in ESTADOS_CON_IA:
            raise ReglaNegocioError(
                "El análisis de IA está disponible solo en Recibido o Diagnóstico.", "IA_ESTADO"
            )
        imagenes = await self._imagenes_elegidas(ticket, entrada)
        diagnostico = DiagnosticoIA(
            tkt_id=ticket.tkt_id,
            usr_id_solicita=actor.id,
            dia_tipo_analisis=entrada.tipo,
            dia_modelo=obtener_configuracion().openai_model,
            dia_sintomas_enviados=ticket.tkt_sintomas_reportados,
            dia_condicion_enviada=ticket.tkt_condicion_recepcion
            if entrada.tipo == TipoAnalisisIA.RECEPCION
            else None,
            dia_accesorios_enviados=ticket.tkt_accesorios_recibidos
            if entrada.tipo == TipoAnalisisIA.RECEPCION
            else None,
        )
        return await self.repo.agregar(diagnostico, imagenes)

    async def _imagenes_elegidas(self, ticket: Ticket, entrada: SolicitudIAEntrada) -> list[int]:
        """RN-19: Imagenes exige de 1 a 3 fotos del mismo ticket; Recepcion no admite fotos."""
        if entrada.tipo == TipoAnalisisIA.RECEPCION:
            if entrada.imagenes:
                raise ReglaNegocioError("El análisis por recepción no usa fotos.", "IA_SIN_FOTOS", "imagenes")
            return []
        posiciones = set(entrada.imagenes)
        if not 1 <= len(posiciones) <= 3:
            raise ReglaNegocioError("Marca de 1 a 3 fotos para el análisis.", "IA_FOTOS", "imagenes")
        del_ticket = {
            i.img_posicion: i.img_id for i in await ImagenesRepositorio(self.s).del_ticket(ticket.tkt_id)
        }
        if not posiciones <= del_ticket.keys():
            raise ReglaNegocioError("Una de las fotos no pertenece a este ticket.", "IA_FOTOS", "imagenes")
        return [del_ticket[p] for p in sorted(posiciones)]

    async def validar(self, dia_id: int, decision: str, actor: Actor) -> DiagnosticoIASalida:
        diagnostico = await self.repo.por_id(dia_id)
        if diagnostico is None:
            raise NoEncontradoError("No encontramos ese análisis.")
        ticket = await TicketsRepositorio(self.s).por_id(diagnostico.tkt_id)
        assert ticket is not None
        TicketsServicio.exigir_responsable(ticket, actor)
        if diagnostico.dia_estado_solicitud != EstadoSolicitudIA.COMPLETADA:
            raise ReglaNegocioError("Solo se valida un análisis completado.", "IA_NO_COMPLETADA")
        if await self._hay_orden_enviada(ticket.tkt_id):
            raise ReglaNegocioError(
                "Ya se envió una orden de trabajo; la decisión no cambia.", "IA_DECISION_CERRADA"
            )
        diagnostico.dia_estado_validacion = EstadoValidacion(decision)
        diagnostico.usr_id_valida, diagnostico.dia_fecha_validacion = actor.id, ahora()
        await self.s.flush()
        return (await self.salidas([diagnostico]))[0]

    async def _hay_orden_enviada(self, tkt_id: int) -> bool:
        return await OrdenesRepositorio(self.s).ultima_enviada(tkt_id) is not None

    # ----- Diagnostico final -----

    async def _final_salida(self, final: DiagnosticoFinal) -> DiagnosticoFinalSalida:
        base = None
        if final.dia_id:
            ia = await self.repo.por_id(final.dia_id)
            base = (
                BaseIASalida(id=ia.dia_id, tipo=ia.dia_tipo_analisis, fecha=ia.dia_fecha_creacion)
                if ia
                else None
            )
        autor = (await self._nombres({final.usr_id}))[final.usr_id]
        return DiagnosticoFinalSalida(
            danio=final.dfi_danio_final,
            procedimiento=final.dfi_procedimiento_final,
            notas=final.dfi_notas,
            basado_en=base,
            autor=autor,
            fecha_actualizacion=final.dfi_fecha_actualizacion,
        )

    async def obtener_final(self, codigo: str, actor: Actor) -> DiagnosticoFinalSalida | None:
        ticket = await self.tickets.obtener(codigo, actor)
        final = await self.repo.final_del_ticket(ticket.tkt_id)
        return await self._final_salida(final) if final else None

    async def guardar_final(
        self, codigo: str, entrada: DiagnosticoFinalEntrada, actor: Actor
    ) -> DiagnosticoFinalSalida:
        ticket = await self.tickets.obtener(codigo, actor)
        TicketsServicio.exigir_responsable(ticket, actor)
        if ticket.tkt_estado_reparacion in ESTADOS_FINALES:
            raise ReglaNegocioError("El ticket ya terminó; el diagnóstico no se edita.", "TICKET_FINALIZADO")
        if entrada.diagnostico_ia_id is not None:
            ia = await self.repo.por_id(entrada.diagnostico_ia_id)
            if (
                ia is None
                or ia.tkt_id != ticket.tkt_id
                or ia.dia_estado_solicitud != EstadoSolicitudIA.COMPLETADA
            ):
                raise ReglaNegocioError(
                    "El análisis vinculado no es válido.", "IA_VINCULO", "diagnostico_ia_id"
                )
        final = await self.repo.final_del_ticket(ticket.tkt_id)
        if final is None:
            final = DiagnosticoFinal(
                tkt_id=ticket.tkt_id, usr_id=actor.id, dfi_danio_final="", dfi_procedimiento_final=""
            )
            self.s.add(final)
        final.dia_id, final.usr_id = entrada.diagnostico_ia_id, actor.id
        final.dfi_danio_final, final.dfi_procedimiento_final = entrada.danio, entrada.procedimiento.strip()
        final.dfi_notas = entrada.notas
        await self.s.flush()
        await self.s.refresh(final)
        return await self._final_salida(final)


# ----- Ejecucion en segundo plano (RNF-09) -----


async def ejecutar_analisis(
    dia_id: int, fabrica: async_sessionmaker[AsyncSession], adaptadores: Adaptadores
) -> None:
    """Llama al modelo fuera de la peticion y guarda el resultado; nunca deja la fila en PENDIENTE."""
    async with fabrica() as sesion:
        diagnostico = await DiagnosticosRepositorio(sesion).por_id(dia_id)
        if diagnostico is None or diagnostico.dia_estado_solicitud != EstadoSolicitudIA.PENDIENTE:
            return
        try:
            solicitud = await _armar_solicitud(sesion, diagnostico, adaptadores)
            limite = adaptadores.configuracion.openai_timeout_s
            resultado = await asyncio.wait_for(adaptadores.ia.analizar(solicitud), timeout=limite)
        except (ErrorAnalisisIA, TimeoutError) as error:
            mensaje = str(error) or "La IA tardó demasiado en responder. Intenta de nuevo."
            diagnostico.dia_estado_solicitud, diagnostico.dia_mensaje_error = (
                EstadoSolicitudIA.FALLIDA,
                mensaje,
            )
        except Exception:
            _log.exception("Fallo inesperado en el análisis %s", dia_id)
            diagnostico.dia_estado_solicitud = EstadoSolicitudIA.FALLIDA
            diagnostico.dia_mensaje_error = "No pudimos completar el análisis. Intenta de nuevo."
        else:
            diagnostico.dia_modelo = resultado.modelo
            diagnostico.dia_danio_sugerido = resultado.danio_sugerido
            diagnostico.dia_procedimiento_sugerido = resultado.procedimiento_sugerido
            diagnostico.dia_confianza = Decimal(str(round(resultado.confianza, 3)))
            diagnostico.dia_respuesta_json = resultado.respuesta_json
            diagnostico.dia_latencia_ms, diagnostico.dia_tokens_totales = (
                resultado.latencia_ms,
                resultado.tokens_totales,
            )
            diagnostico.dia_estado_solicitud = EstadoSolicitudIA.COMPLETADA
            await DiagnosticosRepositorio(sesion).agregar_referencias(
                [
                    ReferenciaDiagnostico(
                        dia_id=dia_id,
                        ref_tipo=TipoReferencia(r.tipo),
                        ref_titulo=r.titulo,
                        ref_url=r.url,
                        ref_fuente=r.fuente,
                    )
                    for r in resultado.referencias
                ]
            )
        await sesion.commit()


async def _armar_solicitud(
    sesion: AsyncSession, d: DiagnosticoIA, adaptadores: Adaptadores
) -> SolicitudAnalisis:
    ticket = await TicketsRepositorio(sesion).por_id(d.tkt_id)
    assert ticket is not None
    imagenes = (await DiagnosticosRepositorio(sesion).imagenes([d.dia_id]))[d.dia_id]
    dispositivo = ticket.dispositivo
    return SolicitudAnalisis(
        tipo=d.dia_tipo_analisis,
        tipo_equipo=dispositivo.tipo.tdi_nombre,
        marca=dispositivo.marca.mar_nombre,
        modelo=dispositivo.dis_modelo,
        color=dispositivo.dis_color,
        sintomas=d.dia_sintomas_enviados,
        condicion=d.dia_condicion_enviada,
        accesorios=d.dia_accesorios_enviados,
        imagenes=[
            ImagenAnalisis(
                i.img_zona_equipo or "",
                await adaptadores.almacenamiento.leer(i.img_clave_almacenamiento),
                i.img_tipo_mime,
            )
            for i in imagenes
        ],
    )


async def cerrar_pendientes_vencidos(sesion: AsyncSession, tiempo_maximo_s: int) -> int:
    """Si el proceso se reinicio a mitad de un analisis, la fila pasa a FALLIDA para permitir reintentar."""
    limite = ahora() - timedelta(seconds=tiempo_maximo_s + MARGEN_PENDIENTE_S)
    pendientes = await DiagnosticosRepositorio(sesion).pendientes_antiguos(limite)
    for d in pendientes:
        d.dia_estado_solicitud = EstadoSolicitudIA.FALLIDA
        d.dia_mensaje_error = "La IA tardó demasiado en responder. Intenta de nuevo."
    return len(pendientes)


__all__ = ["DiagnosticosServicio", "EstadoOrdenTrabajo", "cerrar_pendientes_vencidos", "ejecutar_analisis"]
