/** Piezas de presentacion del detalle del ticket, compartidas por el tecnico y el administrador. */

import {
  Bot,
  ChevronLeft,
  ChevronRight,
  ClipboardCheck,
  Copy,
  ExternalLink,
  FileText,
  History,
  Image as IconoImagen,
  Mail,
  MessageCircle,
  RefreshCw,
  Wrench,
  X,
} from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";
import { Link } from "react-router";

import type { DiagnosticoFinal, DiagnosticoIA, Historial, NotificacionCliente, Orden, TicketDetalle, TicketFila } from "@/api/tipos";
import {
  Alerta,
  Boton,
  BotonIcono,
  DatoFila,
  EstadoVacio,
  Insignia,
  InsigniaEstado,
  InsigniaOrden,
  Panel,
  cx,
  useAvisos,
} from "@/design-system";
import { DetalleAnalisis } from "@/features/shared/AnalisisIA";
import { NOMBRE_AVISO, NOMBRE_ENVIO, NOMBRE_ESTADO, NOMBRE_ITEM } from "@/lib/estados";
import { cantidad, dinero, fecha, fechaHora } from "@/lib/formato";

export function TarjetasResumen({ t, accionFechas }: { t: TicketDetalle; accionFechas?: ReactNode }) {
  const avisos = useAvisos();
  return (
    <div className="grid gap-4 lg:grid-cols-3">
      <Panel
        titulo="Cliente"
        accion={
          <BotonIcono
            icono={Copy}
            etiqueta="Copiar teléfono"
            tamano="sm"
            onClick={() => void navigator.clipboard?.writeText(t.cliente.telefono).then(() => avisos.mostrar("Teléfono copiado"))}
          />
        }
      >
        <dl>
          <DatoFila etiqueta="Nombre">{t.cliente.nombre_completo}</DatoFila>
          <DatoFila etiqueta="Teléfono">
            <span className="tabular">{t.cliente.telefono}</span>
          </DatoFila>
          <DatoFila etiqueta="Correo">{t.cliente.correo}</DatoFila>
          <DatoFila etiqueta="Cédula o RUC">{t.cliente.identificacion ?? "No registrada"}</DatoFila>
        </dl>
      </Panel>
      <Panel titulo="Equipo">
        <dl>
          <DatoFila etiqueta="Tipo">{t.equipo.tipo}</DatoFila>
          <DatoFila etiqueta="Marca">{t.equipo.marca}</DatoFila>
          <DatoFila etiqueta="Modelo">{t.equipo.modelo ?? "No indicado"}</DatoFila>
          <DatoFila etiqueta="Color">{t.equipo.color ?? "No indicado"}</DatoFila>
          <DatoFila etiqueta="Serial">{t.equipo.serial ? <span className="codigo">{t.equipo.serial}</span> : "No registrado"}</DatoFila>
        </dl>
      </Panel>
      <Panel titulo="Reparación">
        <dl>
          <DatoFila etiqueta="Código">
            <span className="codigo text-acento-texto">{t.codigo}</span>
          </DatoFila>
          <DatoFila etiqueta="Estado">
            <InsigniaEstado estado={t.estado} />
          </DatoFila>
          <DatoFila etiqueta="Técnico">{t.tecnico.nombre}</DatoFila>
          <DatoFila etiqueta="Ingreso">{fechaHora(t.fecha_ingreso)}</DatoFila>
          <DatoFila etiqueta="Daño reportado">{t.danio_reportado ?? "No registrado"}</DatoFila>
          <DatoFila etiqueta="Síntomas">{t.sintomas}</DatoFila>
          <DatoFila etiqueta="Estado físico">{t.condicion ?? "Sin observaciones"}</DatoFila>
          <DatoFila etiqueta="Accesorios">{t.accesorios ?? "Ninguno"}</DatoFila>
        </dl>
      </Panel>
      <Panel titulo="Fechas estimadas" accion={accionFechas} className="lg:col-span-2">
        <dl className="grid gap-x-6 sm:grid-cols-2">
          {t.etapas
            .filter((e) => e.estado !== "CANCELADO")
            .map((e) => (
              <DatoFila key={e.estado} etiqueta={NOMBRE_ESTADO[e.estado]}>
                {e.fecha_real ? (
                  <span>
                    {fechaHora(e.fecha_real)} <span className="text-sm text-exito">(real)</span>
                  </span>
                ) : e.fecha_estimada ? (
                  <span>
                    {fechaHora(e.fecha_estimada)} <span className="text-sm text-suave">(estimada)</span>
                  </span>
                ) : (
                  "Sin fecha"
                )}
              </DatoFila>
            ))}
        </dl>
      </Panel>
      <Panel titulo="Confirmación del cliente">
        {t.confirmacion ? (
          <dl>
            <DatoFila etiqueta="Aceptó el">{fechaHora(t.confirmacion.fecha_aceptacion)}</DatoFila>
            <DatoFila etiqueta="Términos">Versión {t.confirmacion.terminos_version}</DatoFila>
            <DatoFila etiqueta="IP">{t.confirmacion.ip_parcial ?? "No registrada"}</DatoFila>
          </dl>
        ) : (
          <p className="text-base text-suave">Sin datos de confirmación.</p>
        )}
      </Panel>
    </div>
  );
}

export function GaleriaFotos({ t }: { t: TicketDetalle }) {
  const [abierta, setAbierta] = useState<number | null>(null);
  const fotos = t.fotos;
  useEffect(() => {
    if (abierta === null) return;
    const teclas = (e: KeyboardEvent) => {
      if (e.key === "Escape") setAbierta(null);
      if (e.key === "ArrowRight") setAbierta((i) => (i === null ? i : (i + 1) % fotos.length));
      if (e.key === "ArrowLeft") setAbierta((i) => (i === null ? i : (i - 1 + fotos.length) % fotos.length));
    };
    document.addEventListener("keydown", teclas);
    return () => document.removeEventListener("keydown", teclas);
  }, [abierta, fotos.length]);
  if (fotos.length === 0) return <EstadoVacio icono={IconoImagen} titulo="Sin fotos" />;
  const actual = abierta !== null ? fotos[abierta] : null;
  return (
    <Panel titulo="Fotos del equipo" subtitulo="Las fotos no se reemplazan después de crear el ticket.">
      <ul className="grid gap-4 sm:grid-cols-3">
        {fotos.map((f, i) => (
          <li key={f.posicion}>
            <button type="button" onClick={() => setAbierta(i)} className="group block w-full overflow-hidden rounded-boton border border-borde text-left">
              <img src={f.url} alt={`Foto: ${f.zona}`} className="aspect-[4/3] w-full object-cover transition-transform group-hover:scale-[1.02]" loading="lazy" />
              <span className="block px-3 py-2 text-sm font-medium text-titulo">{f.zona}</span>
            </button>
          </li>
        ))}
      </ul>
      {actual && (
        <div role="dialog" aria-modal="true" aria-label={`Foto ampliada: ${actual.zona}`} className="fixed inset-0 z-50 flex items-center justify-center bg-black/85 p-4">
          <img src={actual.url} alt={`Foto: ${actual.zona}`} className="max-h-[85vh] max-w-full rounded-boton object-contain" />
          <p className="absolute bottom-6 left-1/2 -translate-x-1/2 rounded-boton bg-black/60 px-3 py-1 text-sm text-white">{actual.zona}</p>
          <div className="absolute top-4 right-4">
            <BotonIcono icono={X} etiqueta="Cerrar visor" tono="barra" onClick={() => setAbierta(null)} autoFocus />
          </div>
          {fotos.length > 1 && (
            <>
              <BotonIcono icono={ChevronLeft} etiqueta="Foto anterior" tono="barra" className="absolute left-4" onClick={() => setAbierta((i) => ((i ?? 0) - 1 + fotos.length) % fotos.length)} />
              <BotonIcono icono={ChevronRight} etiqueta="Foto siguiente" tono="barra" className="absolute right-4" onClick={() => setAbierta((i) => ((i ?? 0) + 1) % fotos.length)} />
            </>
          )}
        </div>
      )}
    </Panel>
  );
}

const NIVELES = { ALTA: { texto: "Alta", tono: "exito" }, MEDIA: { texto: "Media", tono: "advertencia" }, BAJA: { texto: "Baja", tono: "peligro" } } as const;
const DECISIONES = { APROBADO: "Aprobada", AJUSTADO: "Ajustada", RECHAZADO: "Rechazada", PENDIENTE: "Sin decisión" } as const;

export const AVISO_CONFIANZA = "Es una orientación del modelo; no es una probabilidad real ni reemplaza tu criterio técnico.";

/** Resultado de una solicitud de IA: pendiente, completada o fallida (RN-20, RN-21). */
export function TarjetaAnalisis({ d, acciones, alReintentar }: { d: DiagnosticoIA; acciones?: ReactNode; alReintentar?: () => void }) {
  return (
    <article className="rounded-panel border border-borde bg-superficie p-5" aria-live="polite">
      <header className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Bot size={18} className="text-acento-texto" aria-hidden />
          <p className="font-semibold text-titulo">{d.tipo === "IMAGEN" ? "Análisis del formulario y las fotos" : "Análisis del formulario (sin fotos)"}</p>
          <span className="text-sm text-suave">· {fechaHora(d.fecha)}</span>
        </div>
        {d.estado === "COMPLETADA" && <Insignia tono="exito">Completado</Insignia>}
        {d.estado === "FALLIDA" && <Insignia tono="peligro">Fallido</Insignia>}
        {d.estado === "PENDIENTE" && <Insignia tono="info">Pendiente</Insignia>}
      </header>
      {d.estado === "PENDIENTE" && (
        <div className="mt-4 flex items-center gap-3 text-suave" role="status">
          <RefreshCw size={18} className="animate-spin" aria-hidden /> Analizando…
        </div>
      )}
      {d.estado === "FALLIDA" && (
        <div className="mt-4">
          <Alerta tono="peligro" titulo="No se completó el análisis" accion={alReintentar && <Boton variante="secundario" tamano="sm" icono={RefreshCw} onClick={alReintentar}>Reintentar</Boton>}>
            {d.mensaje_error}
          </Alerta>
        </div>
      )}
      {d.estado === "COMPLETADA" && (
        <div className="mt-4 flex flex-col gap-4">
          {d.nivel_confianza && (
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-sm text-suave">Confianza orientativa:</span>
              <Insignia tono={NIVELES[d.nivel_confianza].tono}>{NIVELES[d.nivel_confianza].texto}</Insignia>
              <span className="text-sm text-suave">{AVISO_CONFIANZA}</span>
            </div>
          )}
          {d.detalle ? (
            <DetalleAnalisis detalle={d.detalle} danio={d.danio} />
          ) : (
            <>
              <div>
                <p className="eyebrow text-suave">Daño sugerido</p>
                <p className="mt-1 text-base text-titulo">{d.danio}</p>
              </div>
              <div>
                <p className="eyebrow text-suave">Procedimiento sugerido</p>
                <p className="mt-1 text-base whitespace-pre-line text-titulo">{d.procedimiento}</p>
              </div>
            </>
          )}
          {d.referencias.length > 0 && (
            <div>
              <p className="eyebrow text-suave">Referencias sugeridas por la IA, sin verificar</p>
              <ul className="mt-1 flex flex-col gap-1">
                {d.referencias.map((r) => (
                  <li key={r.url}>
                    <a href={r.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1.5 text-acento-texto hover:underline">
                      {r.titulo}
                      <span className="text-sm text-suave">({r.fuente})</span>
                      <ExternalLink size={14} aria-hidden />
                      <span className="sr-only">(abre en otra pestaña)</span>
                    </a>
                  </li>
                ))}
              </ul>
            </div>
          )}
          <div className="flex flex-wrap items-center gap-2 border-t border-borde-suave pt-3">
            <span className="text-sm text-suave">Decisión:</span>
            <span className={cx("text-sm font-semibold", d.validacion === "PENDIENTE" ? "text-suave" : "text-titulo")}>
              {DECISIONES[d.validacion]}
              {d.validado_por && ` por ${d.validado_por}`}
            </span>
            {acciones && <div className="ml-auto flex flex-wrap gap-2">{acciones}</div>}
          </div>
        </div>
      )}
    </article>
  );
}

export function HistorialAnalisis({ lista }: { lista: DiagnosticoIA[] }) {
  if (lista.length === 0) return null;
  return (
    <Panel titulo="Historial de análisis">
      <ul className="divide-y divide-borde-suave">
        {lista.map((d) => (
          <li key={d.id} className="flex flex-wrap items-center gap-x-4 gap-y-1 py-2 text-sm">
            <span className="font-medium text-titulo">{d.tipo === "IMAGEN" ? "Imágenes" : "Recepción"}</span>
            <span className="text-suave">{d.estado === "COMPLETADA" ? "Completado" : d.estado === "FALLIDA" ? "Fallido" : "Pendiente"}</span>
            <span className="text-suave">{DECISIONES[d.validacion]}</span>
            <span className="text-suave">{d.solicitado_por}</span>
            <span className="ml-auto text-suave">{fechaHora(d.fecha)}</span>
          </li>
        ))}
      </ul>
    </Panel>
  );
}

export function VistaDiagnosticoFinal({ final }: { final: DiagnosticoFinal | null | undefined }) {
  if (!final) return <EstadoVacio icono={ClipboardCheck} titulo="Aún no hay diagnóstico final" />;
  return (
    <Panel titulo="Diagnóstico final" subtitulo={`Registrado por ${final.autor} · ${fechaHora(final.fecha_actualizacion)}`}>
      {final.basado_en && (
        <p className="mb-3 text-sm text-suave">
          Basado en el análisis por {final.basado_en.tipo === "IMAGEN" ? "imágenes" : "recepción"} del {fechaHora(final.basado_en.fecha)}
        </p>
      )}
      <dl>
        <DatoFila etiqueta="Daño identificado">{final.danio}</DatoFila>
        <DatoFila etiqueta="Procedimiento">
          <span className="whitespace-pre-line">{final.procedimiento}</span>
        </DatoFila>
        <DatoFila etiqueta="Notas">{final.notas ?? "Sin notas"}</DatoFila>
      </dl>
    </Panel>
  );
}

/** Danio de una version de la orden: el reportado al ingreso y el encontrado en la revision, si fue otro. */
export function DanioOrden({ orden }: { orden: Orden }) {
  if (!orden.danio_reportado && !orden.danio_encontrado) return null;
  return (
    <dl className="mb-4 grid gap-3 rounded-panel border border-borde-suave bg-superficie-2 p-4 sm:grid-cols-2">
      <div>
        <dt className="text-sm text-suave">Daño reportado al ingreso</dt>
        <dd className="font-medium text-titulo">{orden.danio_reportado ?? "No registrado"}</dd>
      </div>
      <div>
        <dt className="text-sm text-suave">{orden.danio_encontrado ? "Daño encontrado en la revisión" : "Resultado de la revisión"}</dt>
        <dd className="font-medium text-titulo">{orden.danio_encontrado ?? "Se confirmó el daño reportado"}</dd>
      </div>
    </dl>
  );
}

export function LineasOrden({ orden }: { orden: Orden }) {
  return (
    <>
      {/* Celular: una tarjeta por linea, con precio y total siempre visibles */}
      <ul className="flex flex-col gap-2 md:hidden" aria-label="Líneas de la orden de trabajo">
        {orden.lineas.map((l) => (
          <li key={l.id} className="rounded-boton border border-borde-suave bg-superficie-2 px-3 py-2.5">
            <div className="flex items-start justify-between gap-3">
              <span className="min-w-0 break-words text-titulo">{l.descripcion}</span>
              <span className="shrink-0 font-semibold tabular text-titulo">{dinero(l.total)}</span>
            </div>
            <p className="mt-1 text-sm text-suave">
              {NOMBRE_ITEM[l.tipo]} · {cantidad(l.cantidad)} × {dinero(l.precio_unitario)}
            </p>
          </li>
        ))}
      </ul>
      <div className="hidden overflow-x-auto md:block">
      <table className="w-full text-left">
        <thead>
          <tr className="border-b border-borde">
            <th scope="col" className="eyebrow px-3 py-2 text-suave">Tipo</th>
            <th scope="col" className="eyebrow px-3 py-2 text-suave">Descripción</th>
            <th scope="col" className="eyebrow px-3 py-2 text-right text-suave">Cantidad</th>
            <th scope="col" className="eyebrow px-3 py-2 text-right text-suave">Precio unitario</th>
            <th scope="col" className="eyebrow px-3 py-2 text-right text-suave">Total</th>
          </tr>
        </thead>
        <tbody>
          {orden.lineas.map((l) => (
            <tr key={l.id} className="border-b border-borde-suave">
              <td className="px-3 py-2 text-sm text-suave">{NOMBRE_ITEM[l.tipo]}</td>
              <td className="px-3 py-2">{l.descripcion}</td>
              <td className="px-3 py-2 text-right tabular">{cantidad(l.cantidad)}</td>
              <td className="px-3 py-2 text-right tabular">{dinero(l.precio_unitario)}</td>
              <td className="px-3 py-2 text-right font-medium tabular">{dinero(l.total)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>
    </>
  );
}

export function VistaOrdenes({ ordenes }: { ordenes: Orden[] }) {
  if (ordenes.length === 0) return <EstadoVacio icono={FileText} titulo="Aún no hay una orden de trabajo" />;
  return (
    <div className="flex flex-col gap-4">
      {[...ordenes].reverse().map((o) => (
        <Panel
          key={o.id}
          titulo={
            <span className="flex flex-wrap items-center gap-2">
              <span className="codigo">{o.numero}</span> · Versión {o.version} <InsigniaOrden estado={o.estado} />
            </span>
          }
          subtitulo={o.fecha_envio ? `Enviada el ${fechaHora(o.fecha_envio)}${o.fecha_respuesta ? ` · Respuesta el ${fechaHora(o.fecha_respuesta)}` : ""}` : "Borrador"}
          accion={
            o.estado !== "BORRADOR" && (
              <a href={`/api/v1/ordenes/${o.id}/pdf`} className="inline-flex h-8 items-center gap-1.5 rounded-boton border border-borde px-3 text-sm font-medium text-titulo hover:bg-superficie-2">
                <FileText size={16} aria-hidden /> Descargar PDF
              </a>
            )
          }
        >
          <DanioOrden orden={o} />
          <LineasOrden orden={o} />
          <p className="mt-3 text-right text-h2 font-semibold tabular">Total de la orden: {dinero(o.total)}</p>
        </Panel>
      ))}
    </div>
  );
}

export function RegistroAvisos({ avisos, alReintentar, reintentando }: { avisos: NotificacionCliente[]; alReintentar?: (id: number) => void; reintentando?: number | null }) {
  if (avisos.length === 0) return <EstadoVacio icono={MessageCircle} titulo="Sin avisos enviados" />;
  return (
    <Panel titulo="Avisos al cliente">
      <ul className="divide-y divide-borde-suave">
        {avisos.map((a) => (
          <li key={a.id} className="flex flex-wrap items-start gap-3 py-3">
            <span role="img" className="mt-0.5 flex size-8 items-center justify-center rounded-full bg-superficie-2 text-suave" aria-label={a.canal === "WHATSAPP" ? "WhatsApp" : "Correo"}>
              {a.canal === "WHATSAPP" ? <MessageCircle size={16} aria-hidden /> : <Mail size={16} aria-hidden />}
            </span>
            <div className="min-w-0 flex-1">
              <p className="font-medium text-titulo">{NOMBRE_AVISO[a.tipo]}</p>
              <p className="text-sm text-suave">
                {a.destinatario} · {a.intentos} {a.intentos === 1 ? "intento" : "intentos"} · {fechaHora(a.fecha_envio ?? a.fecha)}
              </p>
              {a.estado === "FALLIDO" && a.mensaje_error && <p className="mt-1 text-sm text-peligro">{a.mensaje_error}</p>}
            </div>
            <Insignia tono={a.estado === "FALLIDO" ? "peligro" : a.estado === "PENDIENTE" ? "info" : "exito"}>{NOMBRE_ENVIO[a.estado]}</Insignia>
            {a.estado === "FALLIDO" && alReintentar && a.tipo !== "CONFIRMACION_INGRESO" && (
              <Boton variante="secundario" tamano="sm" icono={RefreshCw} cargando={reintentando === a.id} onClick={() => alReintentar(a.id)}>
                Reintentar
              </Boton>
            )}
          </li>
        ))}
      </ul>
    </Panel>
  );
}

const ICONOS_EVENTO: Record<string, typeof Wrench> = { ESTADO: Wrench, IA: Bot, VALIDACION: Bot, ORDEN: FileText, RESPUESTA: ClipboardCheck, AVISO: MessageCircle, FOTOS: IconoImagen, DIAGNOSTICO_FINAL: ClipboardCheck };

function ListaIngresos({ tickets, base, vacio }: { tickets: TicketFila[]; base: string; vacio: string }) {
  if (tickets.length === 0) return <p className="text-base text-suave">{vacio}</p>;
  return (
    <ul className="divide-y divide-borde-suave">
      {tickets.map((t) => (
        <li key={t.codigo}>
          <Link to={`${base}/${t.codigo}`} className="flex flex-wrap items-center gap-3 py-2 hover:text-acento-texto">
            <span className="codigo text-acento-texto">{t.codigo}</span>
            <span className="min-w-0 flex-1 truncate">{t.equipo}</span>
            <InsigniaEstado estado={t.estado} />
            <span className="text-sm text-suave">{fecha(t.fecha_ingreso)}</span>
          </Link>
        </li>
      ))}
    </ul>
  );
}

export function VistaHistorial({ h, base }: { h: Historial; base: string }) {
  return (
    <div className="grid gap-4 lg:grid-cols-[2fr_1fr]">
      <Panel titulo="Línea de tiempo">
        {h.eventos.length === 0 ? (
          <EstadoVacio icono={History} titulo="Sin eventos" />
        ) : (
          <ol className="flex flex-col">
            {h.eventos.map((e, i) => {
              const Icono = ICONOS_EVENTO[e.tipo] ?? History;
              return (
                <li key={`${e.fecha}-${i}`} className="flex gap-3 border-b border-borde-suave py-3 last:border-b-0">
                  <span className="mt-0.5 flex size-8 shrink-0 items-center justify-center rounded-full bg-superficie-2 text-suave">
                    <Icono size={16} aria-hidden />
                  </span>
                  <div className="min-w-0">
                    <p className="text-base text-titulo">{e.descripcion}</p>
                    <p className="text-sm text-suave">
                      {e.autor ? `${e.autor} · ` : ""}
                      {fechaHora(e.fecha)}
                    </p>
                  </div>
                </li>
              );
            })}
          </ol>
        )}
      </Panel>
      <div className="flex flex-col gap-4">
        <Panel titulo="Ingresos anteriores de este equipo">
          <ListaIngresos tickets={h.ingresos_equipo} base={base} vacio="Es el primer ingreso de este equipo." />
        </Panel>
        <Panel titulo="Otros equipos del cliente">
          <ListaIngresos tickets={h.otros_equipos} base={base} vacio="El cliente no tiene otros equipos registrados." />
        </Panel>
      </div>
    </div>
  );
}

export function BannerCancelacion({ t }: { t: TicketDetalle }) {
  if (!t.cancelacion) return null;
  return (
    <Alerta tono="peligro" titulo="Ticket cancelado">
      Ticket cancelado por rechazo de la orden de trabajo (versión {t.cancelacion.version}) el {fechaHora(t.cancelacion.fecha)}.
    </Alerta>
  );
}
