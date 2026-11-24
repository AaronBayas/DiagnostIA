import { Activity, CheckCircle2, ChevronRight, ClipboardList, XCircle } from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router";

import { useDashboardAdmin, useTicketsDeTecnico } from "@/api/hooks";
import type { DashboardAdmin } from "@/api/tipos";
import { Avatar, Cargando, EncabezadoPagina, EstadoError, EstadoVacio, Esqueleto, InsigniaEstado, Kpi, Modal, Panel, Tabla, cx } from "@/design-system";
import { COLOR_ESTADO, NOMBRE_ESTADO } from "@/lib/estados";
import { duracion, fecha, fechaHora } from "@/lib/formato";

import { RendimientoTecnicos } from "./RendimientoTecnicos";

function variacion(valor: number, sufijo: string): string {
  if (valor === 0) return `Sin cambios ${sufijo}`;
  return `${valor > 0 ? "+" : ""}${valor} ${sufijo}`;
}

export default function DashboardAdmin() {
  const consulta = useDashboardAdmin();
  const hoy = fecha(new Date());
  return (
    <>
      <EncabezadoPagina migas="Panel de control" titulo="Dashboard" descripcion={`Resumen operativo del taller al ${hoy}`} />
      {consulta.isLoading && <EsqueletoPanel />}
      {consulta.error && <EstadoError error={consulta.error} alReintentar={() => void consulta.refetch()} />}
      {consulta.data && <Contenido d={consulta.data} />}
    </>
  );
}

function EsqueletoPanel() {
  return (
    <div className="grid gap-4 md:grid-cols-3">
      {[0, 1, 2].map((i) => (
        <Esqueleto key={i} className="h-32" />
      ))}
      <Esqueleto className="h-72 md:col-span-2" />
      <Esqueleto className="h-72" />
    </div>
  );
}

function Contenido({ d }: { d: DashboardAdmin }) {
  const navegar = useNavigate();
  const [tecnico, setTecnico] = useState<{ id: number; nombre: string } | null>(null);
  const maximo = Math.max(1, ...d.por_estado.map((e) => e.total));
  const maxTiempo = Math.max(1, ...d.tiempos.map((t) => t.segundos ?? 0));
  const i = d.indicadores;
  return (
    <div className="flex flex-col gap-4">
      <div className="grid gap-3 md:grid-cols-3 md:gap-4">
        <Kpi etiqueta="Tickets activos" valor={i.activos} icono={Activity} detalle={variacion(i.variacion_semanal, "frente a la semana pasada")} />
        <Kpi etiqueta="Finalizados del mes" valor={i.finalizados_mes} icono={CheckCircle2} detalle={variacion(i.variacion_mes_anterior, "frente al mes anterior")} />
        <Kpi etiqueta="Cancelados del mes" valor={i.cancelados_mes} icono={XCircle} detalle={`${String(i.porcentaje_cancelados).replace(".", ",")} % de los ingresos del mes`} />
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[1.4fr_1fr]">
        <Panel titulo="Tickets por estado" accion={<Link to="/admin/tickets" className="inline-flex min-h-8 items-center text-sm font-medium text-acento-texto hover:underline">Ver tickets</Link>}>
          <ul className="flex flex-col gap-3">
            {d.por_estado.map((e) => (
              <li key={e.estado}>
                <Link to={`/admin/tickets?estado=${e.estado}`} className="group grid grid-cols-[minmax(0,7.5rem)_minmax(0,1fr)_2.5rem] items-center gap-3 rounded-boton px-1 py-1 hover:bg-superficie-2">
                  <span className="text-base text-titulo">{NOMBRE_ESTADO[e.estado]}</span>
                  <span className="h-2.5 overflow-hidden rounded-full bg-superficie-2">
                    <span className={cx("block h-full rounded-full", COLOR_ESTADO[e.estado].barra)} style={{ width: `${(e.total / maximo) * 100}%` }} />
                  </span>
                  <span className="text-right font-semibold tabular text-titulo">{e.total}</span>
                </Link>
              </li>
            ))}
          </ul>
        </Panel>

        <Panel titulo="Carga por técnico" subtitulo="Técnicos activos y sus tickets abiertos" cuerpoClassName="p-0">
          {d.carga.length === 0 ? (
            <EstadoVacio icono={ClipboardList} titulo="No hay técnicos activos" />
          ) : (
            <ul className="max-h-[396px] divide-y divide-borde-suave overflow-y-auto">
              {d.carga.map((t) => (
                <li key={t.id}>
                  <button type="button" onClick={() => setTecnico({ id: t.id, nombre: t.nombre })} className="transicion flex w-full items-center gap-3 px-5 py-3 text-left hover:bg-superficie-2">
                    <Avatar nombre={t.nombre} foto={t.foto_url} tamano={40} />
                    <span className="min-w-0 flex-1">
                      <span className="block truncate font-medium text-titulo">{t.nombre}</span>
                      <span className="block truncate text-sm text-suave">{t.especialidades.join(", ")}</span>
                      {/* Celular: la carga va bajo el nombre para que el nombre no se corte */}
                      <span className="block text-sm text-titulo tabular sm:hidden">
                        {t.tickets_activos} {t.tickets_activos === 1 ? "ticket activo" : "tickets activos"}
                      </span>
                    </span>
                    <span className="hidden shrink-0 text-sm whitespace-nowrap text-titulo tabular sm:inline">
                      {t.tickets_activos} {t.tickets_activos === 1 ? "ticket activo" : "tickets activos"}
                    </span>
                    <ChevronRight size={18} className="text-tenue" aria-hidden />
                  </button>
                </li>
              ))}
            </ul>
          )}
        </Panel>
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-[1fr_1.4fr]">
        <Panel titulo="Tiempo promedio por estado" subtitulo="Últimos 28 días">
          <ul className="flex flex-col gap-4">
            {d.tiempos.map((t) => (
              <li key={t.estado} className="grid grid-cols-[minmax(0,7.5rem)_minmax(0,1fr)_5rem] items-center gap-3">
                <span className="text-base text-titulo">{NOMBRE_ESTADO[t.estado]}</span>
                <span className="h-2.5 overflow-hidden rounded-full bg-superficie-2">
                  <span className={cx("block h-full rounded-full", COLOR_ESTADO[t.estado].barra)} style={{ width: `${((t.segundos ?? 0) / maxTiempo) * 100}%` }} />
                </span>
                <span className="text-right text-sm font-semibold tabular text-titulo">{duracion(t.segundos)}</span>
              </li>
            ))}
          </ul>
        </Panel>

        <Panel titulo="Últimos tickets" cuerpoClassName="p-0 sm:p-0">
          <div className="p-3 md:p-0">
            <Tabla
              filas={d.ultimos}
              clave={(t) => t.codigo}
              alAbrir={(t) => navegar(`/admin/tickets/${t.codigo}`)}
              etiquetaFila={(t) => `Abrir ticket ${t.codigo}`}
              vacio={<EstadoVacio icono={ClipboardList} titulo="Aún no hay tickets" />}
              columnas={[
                { id: "codigo", titulo: "Código", celda: (t) => <span className="codigo text-acento-texto">{t.codigo}</span> },
                { id: "equipo", titulo: "Equipo", celda: (t) => t.equipo },
                { id: "cliente", titulo: "Cliente", celda: (t) => t.cliente },
                { id: "estado", titulo: "Estado", celda: (t) => <InsigniaEstado estado={t.estado} /> },
                { id: "fecha", titulo: "Ingreso", celda: (t) => <span className="text-sm text-suave">{fechaHora(t.fecha_ingreso)}</span> },
              ]}
              tarjeta={(t) => (
                <div className="flex flex-col gap-1">
                  <div className="flex items-center justify-between">
                    <span className="codigo text-acento-texto">{t.codigo}</span>
                    <InsigniaEstado estado={t.estado} />
                  </div>
                  <span className="text-titulo">{t.equipo}</span>
                  <span className="text-sm text-suave">
                    {t.cliente} · {fechaHora(t.fecha_ingreso)}
                  </span>
                </div>
              )}
            />
          </div>
        </Panel>
      </div>

      <RendimientoTecnicos />

      <DialogoTicketsTecnico tecnico={tecnico} alCerrar={() => setTecnico(null)} />
    </div>
  );
}

export function DialogoTicketsTecnico({ tecnico, alCerrar }: { tecnico: { id: number; nombre: string } | null; alCerrar: () => void }) {
  const tickets = useTicketsDeTecnico(tecnico?.id ?? null);
  const navegar = useNavigate();
  return (
    <Modal abierto={tecnico !== null} alCerrar={alCerrar} titulo={`Tickets de ${tecnico?.nombre ?? ""}`} ancho="lg">
      {tickets.isLoading && <Cargando />}
      {tickets.data && tickets.data.length === 0 && <EstadoVacio icono={ClipboardList} titulo="No tiene tickets activos" />}
      {tickets.data && tickets.data.length > 0 && (
        <ul className="divide-y divide-borde-suave">
          {tickets.data.map((t) => (
            <li key={t.codigo}>
              <button
                type="button"
                onClick={() => {
                  alCerrar();
                  navegar(`/admin/tickets/${t.codigo}`);
                }}
                className="transicion flex w-full flex-wrap items-center gap-3 px-2 py-3 text-left hover:bg-superficie-2"
              >
                <span className="codigo text-acento-texto">{t.codigo}</span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-titulo">{t.equipo}</span>
                  <span className="block truncate text-sm text-suave">{t.cliente}</span>
                </span>
                <InsigniaEstado estado={t.estado} />
              </button>
            </li>
          ))}
        </ul>
      )}
    </Modal>
  );
}
