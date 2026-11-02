import { CheckCircle2, ChevronDown, Download, MapPin, RefreshCw, XCircle } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, Navigate } from "react-router";

import { ErrorApi } from "@/api/cliente";
import { useConfiguracionPublica, useResponderOrden, useSeguimiento } from "@/api/hooks";
import type { OrdenPendiente, OrdenPublica, Seguimiento } from "@/api/tipos";
import { Alerta, Boton, DatoFila, EstadoError, Esqueleto, InsigniaEstado, InsigniaOrden, LineaTiempo, Modal, Panel, cx, useAvisos } from "@/design-system";
import { COLOR_ESTADO, ETAPAS, FRASE_CLIENTE, NOMBRE_ESTADO } from "@/lib/estados";
import { cantidad, dinero, fecha, fechaHora, hace } from "@/lib/formato";

import { BotonOtroCodigo, BotonWhatsApp, PublicoLayout } from "./PublicoLayout";

export default function Resultado() {
  const consulta = useSeguimiento();
  const [, refrescar] = useState(0);
  useEffect(() => {
    const id = window.setInterval(() => refrescar((n) => n + 1), 30_000);
    return () => window.clearInterval(id);
  }, []);
  if (consulta.error instanceof ErrorApi && consulta.error.estado === 401) return <Navigate to="/seguimiento" replace />;
  return (
    <PublicoLayout titulo="Estado de tu reparación" conSalida>
      {consulta.isLoading && <EsqueletoResultado />}
      {consulta.error && (
        <EstadoError
          error={consulta.error}
          alReintentar={() => void consulta.refetch()}
          accionExtra={
            <Link to="/seguimiento" className="inline-flex h-10 items-center px-4 font-medium text-acento-texto hover:underline">
              Volver al inicio
            </Link>
          }
        />
      )}
      {consulta.data && <Contenido s={consulta.data} actualizado={consulta.dataUpdatedAt} actualizando={consulta.isFetching} alActualizar={() => void consulta.refetch()} />}
    </PublicoLayout>
  );
}

function EsqueletoResultado() {
  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_320px]" aria-label="Cargando tu reparación">
      <div className="flex flex-col gap-4">
        <Esqueleto className="h-36" />
        <Esqueleto className="h-80" />
      </div>
      <Esqueleto className="h-64" />
    </div>
  );
}

function Contenido({ s, actualizado, actualizando, alActualizar }: { s: Seguimiento; actualizado: number; actualizando: boolean; alActualizar: () => void }) {
  if (s.estado === "CANCELADO") return <Cancelado s={s} />;
  const frase = FRASE_CLIENTE[s.estado];
  const color = COLOR_ESTADO[s.estado];
  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_320px]">
      <div className="flex min-w-0 flex-col gap-4">
        <section className={cx("overflow-hidden rounded-panel border border-borde bg-superficie shadow-panel")}>
          <div className={cx("h-1.5", color.barra)} aria-hidden />
          <div className="p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <InsigniaEstado estado={s.estado} />
              <p className="text-sm text-suave">
                Código <span className="codigo text-titulo">{s.codigo}</span>
              </p>
            </div>
            <h1 className="mt-3 text-h1">
              {frase.titulo}
              {s.estado === "LISTO" ? "" : ","} {s.estado === "LISTO" ? "" : s.nombre_cliente}
            </h1>
            {s.orden_pendiente ? (
              <div className="mt-2 flex flex-wrap items-center gap-3">
                <p className="text-h3 font-semibold text-advertencia">Necesitamos tu respuesta para continuar</p>
                <Boton tamano="sm" onClick={() => document.getElementById("orden-pendiente")?.scrollIntoView({ behavior: "smooth" })}>
                  Revisar orden de trabajo
                </Boton>
              </div>
            ) : (
              <p className="mt-2 text-h3 text-suave">{frase.sigue}</p>
            )}
            <div className="mt-4 flex flex-wrap items-center gap-3 text-sm text-suave">
              <span aria-live="polite">Actualizado {hace(new Date(actualizado))}</span>
              <button type="button" onClick={alActualizar} className="inline-flex items-center gap-1 font-medium text-acento-texto hover:underline" disabled={actualizando}>
                <RefreshCw size={14} className={actualizando ? "animate-spin" : ""} aria-hidden /> Actualizar ahora
              </button>
            </div>
          </div>
        </section>

        {s.estado === "LISTO" && <ListoParaRetirar s={s} />}
        {s.orden_pendiente && <OrdenPendienteTarjeta orden={s.orden_pendiente} />}
        <Progreso s={s} />
        <HistorialOrdenes s={s} />
      </div>
      <Lateral s={s} />
    </div>
  );
}

function Progreso({ s }: { s: Seguimiento }) {
  const indiceActual = ETAPAS.indexOf(s.estado);
  return (
    <Panel titulo="Progreso de tu reparación">
      <LineaTiempo
        elementos={s.etapas
          .filter((e) => e.estado !== "CANCELADO")
          .map((e, i) => {
            const estado = i < indiceActual || (i === indiceActual && s.estado === "LISTO") ? "cumplida" : i === indiceActual ? "actual" : "futura";
            let detalle: React.ReactNode = e.fecha_estimada ? `Fecha estimada: ${fechaHora(e.fecha_estimada)}` : null;
            if (e.estado === "RECIBIDO") detalle = `Recibido el ${fechaHora(e.fecha_real)}`;
            else if (estado === "cumplida")
              detalle = (
                <>
                  Completado el {fechaHora(e.fecha_real)}
                  {e.fecha_estimada && <span className="block text-xs">Estimado: {fechaHora(e.fecha_estimada)}</span>}
                </>
              );
            else if (estado === "actual") detalle = `En curso · estimado ${e.fecha_estimada ? fechaHora(e.fecha_estimada) : "por confirmar"}`;
            return { id: e.estado, titulo: NOMBRE_ESTADO[e.estado], detalle, estado };
          })}
      />
      <p className="mt-5 border-t border-borde-suave pt-4 text-sm text-suave">
        Las fechas estimadas pueden cambiar según la complejidad del daño y la disponibilidad de repuestos.
      </p>
    </Panel>
  );
}

const FONDO_CAMBIO = { NUEVA: "bg-exito-fondo", MODIFICADA: "bg-advertencia-fondo", ELIMINADA: "" } as const;
const TEXTO_CAMBIO = { NUEVA: "Nueva", MODIFICADA: "Modificada", ELIMINADA: "Eliminada" } as const;

/** Danio del equipo en lenguaje del cliente: lo que reporto y lo que encontro el tecnico, si fue otro. */
function DanioPublico({ reportado, encontrado }: { reportado?: string | null; encontrado?: string | null }) {
  if (!reportado && !encontrado) return null;
  return (
    <div className="mt-4 rounded-panel bg-superficie-2 p-4">
      <p className="font-semibold text-titulo">Daño de tu equipo</p>
      <dl className="mt-2 grid gap-2 sm:grid-cols-2">
        <div>
          <dt className="text-sm text-suave">Lo que nos reportaste</dt>
          <dd className="text-base text-titulo">{reportado ?? "No se registró al ingreso"}</dd>
        </div>
        <div>
          <dt className="text-sm text-suave">Lo que encontramos al revisarlo</dt>
          <dd className="text-base font-medium text-titulo">{encontrado ?? "Confirmamos el daño que nos reportaste"}</dd>
        </div>
      </dl>
    </div>
  );
}

function TablaOrden({ orden }: { orden: OrdenPublica }) {
  return (
    <div className="-mx-1 overflow-x-auto">
      <table className="w-full min-w-[480px] text-left">
        <thead>
          <tr className="border-b border-borde">
            <th scope="col" className="eyebrow px-2 py-2 text-suave">Descripción</th>
            <th scope="col" className="eyebrow px-2 py-2 text-right text-suave">Cantidad</th>
            <th scope="col" className="eyebrow px-2 py-2 text-right text-suave">Precio</th>
            <th scope="col" className="eyebrow px-2 py-2 text-right text-suave">Importe</th>
          </tr>
        </thead>
        <tbody>
          {orden.lineas.map((l, i) => (
            <tr key={`${l.descripcion}-${i}`} className={cx("border-b border-borde-suave", l.cambio && FONDO_CAMBIO[l.cambio])}>
              <td className={cx("px-2 py-2", l.cambio === "ELIMINADA" && "text-suave line-through")}>
                {l.descripcion}
                {l.cambio && <span className="ml-2 text-xs font-semibold text-suave no-underline">{TEXTO_CAMBIO[l.cambio]}</span>}
                {l.antes && <span className="block text-xs text-suave">Antes: {l.antes}</span>}
              </td>
              <td className={cx("px-2 py-2 text-right tabular", l.cambio === "ELIMINADA" && "line-through")}>{cantidad(l.cantidad)}</td>
              <td className={cx("px-2 py-2 text-right tabular", l.cambio === "ELIMINADA" && "line-through")}>{dinero(l.precio_unitario)}</td>
              <td className={cx("px-2 py-2 text-right font-medium tabular", l.cambio === "ELIMINADA" && "line-through")}>{dinero(l.importe)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function OrdenPendienteTarjeta({ orden }: { orden: OrdenPendiente }) {
  const [decision, setDecision] = useState<"ACEPTADA" | "RECHAZADA" | null>(null);
  const [verAnterior, setVerAnterior] = useState(false);
  const responder = useResponderOrden();
  const avisos = useAvisos();
  const costo = dinero(orden.costo_revision);
  const confirmar = () =>
    decision &&
    responder.mutate(
      { version: orden.version, decision },
      {
        onSuccess: () => {
          setDecision(null);
          if (decision === "ACEPTADA") avisos.mostrar("Gracias, continuamos con tu reparación");
          window.scrollTo({ top: 0, behavior: "smooth" });
        },
      },
    );
  return (
    <section id="orden-pendiente" className="scroll-mt-4 rounded-panel border-2 border-acento bg-superficie p-5 shadow-panel">
      <div className="flex flex-wrap items-center gap-2">
        <h2 className="text-h2">{orden.version === 1 ? "Tu autorización es necesaria" : "Actualizamos tu orden de trabajo"}</h2>
        {orden.version > 1 && <span className="rounded-campo bg-acento-suave px-2 py-0.5 text-xs font-semibold text-acento-texto">Versión {orden.version}</span>}
      </div>
      <p className="mt-1 text-sm text-suave">
        Orden de trabajo <span className="codigo">{orden.numero}</span> · enviada el {fechaHora(orden.fecha_envio)}
      </p>
      <DanioPublico reportado={orden.danio_reportado} encontrado={orden.danio_encontrado} />
      <div className="mt-4">
        <TablaOrden orden={orden} />
      </div>
      <div className="mt-4 flex items-baseline justify-between gap-3 border-t border-borde-suave pt-4">
        <span className="text-base text-suave">Total a autorizar</span>
        <span className="text-kpi font-semibold tabular text-titulo">{dinero(orden.total)}</span>
      </div>

      <div className="mt-5 rounded-boton bg-superficie-2 p-4">
        <p className="font-semibold text-titulo">Antes de decidir</p>
        <ul className="mt-2 flex flex-col gap-2 text-base">
          <li>
            <span className="font-semibold text-exito">Si aceptas:</span> autorizas el total y continuamos con la reparación. Pagas al retirar tu equipo.
          </li>
          <li>
            <span className="font-semibold text-peligro">Si rechazas:</span> la reparación se cancela de forma definitiva y no se hará ningún trabajo adicional. Se cobrará{" "}
            <span className="font-semibold">{costo}</span> por la revisión y el diagnóstico ya realizados. Te contactaremos para coordinar el pago de ese valor y la devolución de tu equipo.
          </li>
        </ul>
        <a href="/terminos" target="_blank" rel="noopener noreferrer" className="mt-3 inline-block text-sm font-medium text-acento-texto hover:underline">
          Leer términos y condiciones
        </a>
      </div>

      {responder.error && (
        <div className="mt-4">
          <Alerta tono="peligro">{responder.error.message}</Alerta>
        </div>
      )}
      <div className="mt-5 flex flex-col-reverse gap-2 sm:flex-row sm:justify-between">
        <Boton variante="secundario" tamano="lg" onClick={() => setDecision("RECHAZADA")}>
          Rechazar
        </Boton>
        <Boton tamano="lg" icono={CheckCircle2} onClick={() => setDecision("ACEPTADA")}>
          Aceptar orden de trabajo
        </Boton>
      </div>

      {orden.anterior && (
        <div className="mt-5 border-t border-borde-suave pt-4">
          <button type="button" aria-expanded={verAnterior} onClick={() => setVerAnterior((v) => !v)} className="inline-flex items-center gap-1 text-sm font-medium text-acento-texto">
            <ChevronDown size={16} className={verAnterior ? "rotate-180" : ""} aria-hidden /> Ver versión anterior
          </button>
          {verAnterior && (
            <div className="mt-3 opacity-80">
              <p className="mb-2 text-sm text-suave">
                Versión {orden.anterior.version} · {dinero(orden.anterior.total)} · <InsigniaOrden estado={orden.anterior.estado} />
              </p>
              <TablaOrden orden={orden.anterior} />
            </div>
          )}
        </div>
      )}

      <Modal
        abierto={decision === "ACEPTADA"}
        alCerrar={() => setDecision(null)}
        titulo={`¿Aceptar la orden por ${dinero(orden.total)}?`}
        ancho="sm"
        pie={
          <>
            <Boton variante="secundario" onClick={() => setDecision(null)}>Volver</Boton>
            <Boton cargando={responder.isPending} onClick={confirmar} data-autofocus>Sí, aceptar</Boton>
          </>
        }
      >
        Autorizas el total y continuamos con la reparación. Pagas al retirar tu equipo.
      </Modal>
      <Modal
        abierto={decision === "RECHAZADA"}
        alCerrar={() => setDecision(null)}
        titulo="¿Rechazar la orden de trabajo?"
        ancho="sm"
        pie={
          <>
            <Boton variante="secundario" onClick={() => setDecision(null)} data-autofocus>Volver</Boton>
            <Boton variante="peligro" cargando={responder.isPending} onClick={confirmar}>Sí, rechazar y cancelar la reparación</Boton>
          </>
        }
      >
        La reparación se cancela de forma definitiva y no se hará ningún trabajo adicional. Se cobrará <strong>{costo}</strong> por la revisión y el diagnóstico ya realizados. Te contactaremos para coordinar el pago y la devolución de tu equipo.
      </Modal>
    </section>
  );
}

function HistorialOrdenes({ s }: { s: Seguimiento }) {
  if (s.historial_ordenes.length === 0) return null;
  return (
    <Panel titulo="Historial de órdenes de trabajo">
      <ul className="divide-y divide-borde-suave">
        {s.historial_ordenes.map((o) => (
          <li key={o.version} className="flex flex-wrap items-center gap-3 py-2">
            <span className="font-medium text-titulo">Versión {o.version}</span>
            <span className="text-sm text-suave">{fecha(o.fecha)}</span>
            <span className="ml-auto font-medium tabular">{dinero(o.total)}</span>
            <InsigniaOrden estado={o.estado} />
          </li>
        ))}
      </ul>
    </Panel>
  );
}

function ListoParaRetirar({ s }: { s: Seguimiento }) {
  const cfg = useConfiguracionPublica();
  const mapa = `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(cfg.data?.direccion ?? "")}`;
  return (
    <section className="rounded-panel border-2 border-listo bg-listo-fondo p-5">
      <h2 className="flex items-center gap-2 text-h2">
        <CheckCircle2 size={20} className="text-listo" aria-hidden /> Listo para retirar
      </h2>
      <dl className="mt-3">
        <DatoFila etiqueta="Horario">{cfg.data?.horario}</DatoFila>
        <DatoFila etiqueta="Dirección">{cfg.data?.direccion}</DatoFila>
        <DatoFila etiqueta="Teléfono">{cfg.data?.telefono}</DatoFila>
      </dl>
      <div className="mt-4 flex flex-col gap-2 sm:flex-row">
        <a href={mapa} target="_blank" rel="noopener noreferrer" className="inline-flex h-12 items-center justify-center gap-2 rounded-boton border border-borde bg-superficie px-5 font-medium text-titulo hover:bg-superficie-2">
          <MapPin size={18} aria-hidden /> Cómo llegar
        </a>
        {s.version_aceptada && (
          <a href={`/api/v1/publico/ordenes/${s.version_aceptada}/pdf`} className="inline-flex h-12 items-center justify-center gap-2 rounded-boton bg-acento px-5 font-medium text-sobre-acento hover:bg-acento-hover">
            <Download size={18} aria-hidden /> Descargar orden de trabajo (PDF)
          </a>
        )}
      </div>
    </section>
  );
}

function Lateral({ s }: { s: Seguimiento }) {
  return (
    <aside className="flex flex-col gap-4">
      <Panel titulo="Tu equipo">
        <dl>
          <DatoFila etiqueta="Tipo">{s.equipo.tipo}</DatoFila>
          <DatoFila etiqueta="Marca">{s.equipo.marca}</DatoFila>
          <DatoFila etiqueta="Modelo">{s.equipo.modelo ?? "No indicado"}</DatoFila>
          <DatoFila etiqueta="Color">{s.equipo.color ?? "No indicado"}</DatoFila>
          <DatoFila etiqueta="Serial">{s.equipo.serial ? <span className="codigo">{s.equipo.serial}</span> : "No registrado"}</DatoFila>
          <DatoFila etiqueta="Ingreso">{fecha(s.equipo.fecha_ingreso)}</DatoFila>
          {s.danio_reportado && <DatoFila etiqueta="Daño que reportaste">{s.danio_reportado}</DatoFila>}
          {s.danio_encontrado && <DatoFila etiqueta="Daño que encontramos">{s.danio_encontrado}</DatoFila>}
        </dl>
      </Panel>
      <BotonWhatsApp codigo={s.codigo} bloque />
      <BotonOtroCodigo bloque />
    </aside>
  );
}

function Cancelado({ s }: { s: Seguimiento }) {
  const c = s.cancelacion;
  return (
    <div className="grid gap-4 lg:grid-cols-[1fr_320px]">
      <div className="flex flex-col gap-4">
        <section className="rounded-panel border border-borde bg-superficie p-5 shadow-panel">
          <span className="flex size-12 items-center justify-center rounded-full bg-cancelado-fondo text-cancelado">
            <XCircle size={24} aria-hidden />
          </span>
          <h1 className="mt-3 text-h1">Tu reparación fue cancelada</h1>
          {c && (
            <p className="mt-2 text-base text-texto">
              Registramos el rechazo de la orden de trabajo (versión {c.version}) el {fechaHora(c.fecha)}. No se hará ningún trabajo adicional. El costo de revisión es{" "}
              <strong>{dinero(c.costo_revision)}</strong>. Te contactaremos para coordinar el pago y la devolución de tu equipo.
            </p>
          )}
        </section>
        <Panel titulo="Progreso de tu reparación">
          <LineaTiempo
            elementos={[
              ...s.etapas
                .filter((e) => e.estado !== "CANCELADO" && e.fecha_real)
                .map((e) => ({ id: e.estado, titulo: NOMBRE_ESTADO[e.estado], detalle: `Completado el ${fechaHora(e.fecha_real)}`, estado: "cumplida" as const })),
              { id: "CANCELADO", titulo: "Cancelado", detalle: c ? fechaHora(c.fecha) : undefined, estado: "cancelada" as const },
            ]}
          />
        </Panel>
        <HistorialOrdenes s={s} />
      </div>
      <Lateral s={s} />
    </div>
  );
}
