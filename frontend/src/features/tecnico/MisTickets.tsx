import { Columns3, List, Search } from "lucide-react";
import { useState } from "react";
import { Link, useSearchParams } from "react-router";

import { useMisTickets } from "@/api/hooks";
import type { EstadoReparacion } from "@/api/tipos";
import { Campo, EncabezadoPagina, Entrada, EstadoError, Esqueleto, Panel, PuntoEstado, Selector, cx } from "@/design-system";
import { useBusquedaDiferida } from "@/features/admin/Tickets";
import { ETAPAS, NOMBRE_ESTADO } from "@/lib/estados";
import { fecha } from "@/lib/formato";

import { TablaTickets } from "./Dashboard";

type Vista = "lista" | "kanban";
const CLAVE_VISTA = "dg-vista-tickets";

function vistaGuardada(): Vista {
  try {
    return localStorage.getItem(CLAVE_VISTA) === "kanban" ? "kanban" : "lista";
  } catch {
    return "lista";
  }
}

export default function MisTickets() {
  const [vista, setVista] = useState<Vista>(vistaGuardada);
  const [parametros, setParametros] = useSearchParams();
  const filtros = { q: parametros.get("q") ?? "", estado: parametros.get("estado") ?? "", orden: parametros.get("orden") ?? "recientes" };
  const consulta = useMisTickets(filtros);
  const cambiar = (clave: string, valor: string) => {
    const nuevos = new URLSearchParams(parametros);
    if (valor) nuevos.set(clave, valor);
    else nuevos.delete(clave);
    setParametros(nuevos, { replace: true });
  };
  const [texto, setTexto] = useBusquedaDiferida(filtros.q, (v) => cambiar("q", v));
  const elegirVista = (v: Vista) => {
    setVista(v);
    try {
      localStorage.setItem(CLAVE_VISTA, v);
    } catch {
      /* sin almacenamiento */
    }
  };
  const tickets = consulta.data?.elementos ?? [];

  return (
    <>
      <EncabezadoPagina
        migas="Panel de control / Mis tickets"
        titulo="Mis tickets"
        descripcion="Los equipos que tienes a cargo."
        accion={
          <div role="group" aria-label="Vista" className="inline-flex rounded-boton border border-borde bg-superficie p-0.5">
            {(
              [
                ["lista", "Lista", List],
                ["kanban", "Kanban", Columns3],
              ] as const
            ).map(([v, texto, Icono]) => (
              <button
                key={v}
                type="button"
                aria-pressed={vista === v}
                onClick={() => elegirVista(v)}
                className={cx("inline-flex h-9 items-center gap-1.5 rounded-[6px] px-3 text-sm font-medium", vista === v ? "bg-acento text-sobre-acento" : "text-suave hover:text-titulo")}
              >
                <Icono size={16} aria-hidden /> {texto}
              </button>
            ))}
          </div>
        }
      />
      <Panel cuerpoClassName="p-4">
        <div className="grid gap-3 md:grid-cols-[2fr_1fr_1fr]">
          <Campo etiqueta="Buscar">
            <Entrada icono={<Search size={16} />} placeholder="Código, cliente, equipo o serial" value={texto} onChange={(e) => setTexto(e.target.value)} />
          </Campo>
          <Campo etiqueta="Estado">
            <Selector value={filtros.estado} onChange={(e) => cambiar("estado", e.target.value)}>
              <option value="">Todos</option>
              {(Object.keys(NOMBRE_ESTADO) as EstadoReparacion[]).map((e) => (
                <option key={e} value={e}>
                  {NOMBRE_ESTADO[e]}
                </option>
              ))}
            </Selector>
          </Campo>
          <Campo etiqueta="Orden">
            <Selector value={filtros.orden} onChange={(e) => cambiar("orden", e.target.value)}>
              <option value="recientes">Más recientes</option>
              <option value="antiguos">Más antiguos</option>
            </Selector>
          </Campo>
        </div>
      </Panel>

      <div className="mt-4">
        {consulta.isLoading && <Esqueleto className="h-64" />}
        {consulta.error && <EstadoError error={consulta.error} alReintentar={() => void consulta.refetch()} />}
        {consulta.data && vista === "lista" && (
          <Panel cuerpoClassName="p-3 md:p-0">
            <TablaTickets filas={tickets} vacio="No hay tickets con esos filtros" />
          </Panel>
        )}
        {consulta.data && vista === "kanban" && (
          <div className="grid grid-cols-1 gap-3 pb-2 md:snap-x md:auto-cols-[minmax(13rem,1fr)] md:grid-flow-col md:grid-cols-none md:overflow-x-auto">
            {/* Celular: columnas apiladas. Desde md: columnas de al menos 13rem en una fila que se desplaza a lo ancho
                cuando no caben (tableta y escritorio con la barra lateral), en lugar de encogerse y montarse. */}
            {ETAPAS.map((estado) => {
              const columna = tickets.filter((t) => t.estado === estado);
              return (
                <section key={estado} aria-label={NOMBRE_ESTADO[estado]} className="flex min-w-0 snap-start flex-col rounded-panel border border-borde bg-superficie-2">
                  <header className="flex items-center justify-between border-b border-borde px-3 py-2.5">
                    <span className="flex items-center gap-2 text-sm font-semibold text-titulo">
                      <PuntoEstado estado={estado} /> {NOMBRE_ESTADO[estado]}
                    </span>
                    <span className="rounded-full bg-superficie px-2 text-xs font-semibold text-suave tabular">{columna.length}</span>
                  </header>
                  <ul className="flex flex-col gap-2 p-2">
                    {columna.map((t) => (
                      <li key={t.codigo}>
                        <Link to={`/tecnico/tickets/${t.codigo}`} className="transicion block rounded-boton border border-borde bg-superficie p-3 hover:border-acento-foco">
                          <span className="codigo text-sm text-acento-texto">{t.codigo}</span>
                          <span className="mt-1 block break-words text-base text-titulo">{t.equipo}</span>
                          <span className="block text-sm text-suave">{t.cliente}</span>
                          <span className="mt-1 flex justify-between text-xs text-suave">
                            <span className="codigo">{t.serial ?? ""}</span>
                            <span>{fecha(t.fecha_ingreso)}</span>
                          </span>
                        </Link>
                      </li>
                    ))}
                    {columna.length === 0 && <li className="px-2 py-4 text-center text-sm text-tenue">Sin tickets</li>}
                  </ul>
                </section>
              );
            })}
          </div>
        )}
        {consulta.data && (
          <p className="mt-3 text-sm text-suave" aria-live="polite">
            {consulta.data.total} {consulta.data.total === 1 ? "ticket encontrado" : "tickets encontrados"}
          </p>
        )}
      </div>
    </>
  );
}
