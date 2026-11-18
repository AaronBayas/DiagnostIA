import { ClipboardList, Mail, PlusCircle, Search } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router";

import { useBusquedaRapida, useDashboardTecnico, useUsuarioActual } from "@/api/hooks";
import type { TicketFila } from "@/api/tipos";
import { Boton, Campo, EncabezadoPagina, Entrada, EstadoError, EstadoVacio, Esqueleto, InsigniaEstado, Panel, PuntoEstado, Tabla } from "@/design-system";
import { NOMBRE_ESTADO } from "@/lib/estados";
import { cuentaRegresiva, fecha, fechaHora, horaLocal } from "@/lib/formato";

function saludo(): string {
  const hora = horaLocal(new Date());
  if (hora < 12) return "Buen día";
  if (hora < 19) return "Buenas tardes";
  return "Buenas noches";
}

export function TablaTickets({ filas, vacio }: { filas: TicketFila[]; vacio: string }) {
  const navegar = useNavigate();
  return (
    <Tabla
      filas={filas}
      clave={(t) => t.codigo}
      alAbrir={(t) => navegar(`/tecnico/tickets/${t.codigo}`)}
      etiquetaFila={(t) => `Abrir ticket ${t.codigo}`}
      vacio={<EstadoVacio icono={ClipboardList} titulo={vacio} />}
      columnas={[
        { id: "codigo", titulo: "Código", celda: (t) => <span className="codigo text-acento-texto">{t.codigo}</span> },
        { id: "cliente", titulo: "Cliente", celda: (t) => t.cliente },
        { id: "equipo", titulo: "Equipo", celda: (t) => t.equipo },
        { id: "serial", titulo: "Serial", celda: (t) => <span className="codigo text-sm text-suave">{t.serial ?? "—"}</span> },
        { id: "estado", titulo: "Estado", celda: (t) => <InsigniaEstado estado={t.estado} /> },
        { id: "fecha", titulo: "Fecha", celda: (t) => <span className="text-sm text-suave">{fechaHora(t.fecha_ingreso)}</span> },
      ]}
      tarjeta={(t) => (
        <div className="flex flex-col gap-1">
          <div className="flex items-center justify-between gap-2">
            <span className="codigo text-acento-texto">{t.codigo}</span>
            <InsigniaEstado estado={t.estado} />
          </div>
          <span className="text-titulo">{t.equipo}</span>
          <span className="text-sm text-suave">
            {t.cliente} · {fecha(t.fecha_ingreso)}
          </span>
        </div>
      )}
    />
  );
}

function BusquedaRapida() {
  const [texto, setTexto] = useState("");
  const resultados = useBusquedaRapida(texto);
  const navegar = useNavigate();
  return (
    <Panel titulo="Búsqueda rápida" subtitulo="Por código o número de serie">
      <Campo etiqueta="Código o serial">
        <Entrada
          icono={<Search size={16} />}
          placeholder="Escribe al menos 3 caracteres"
          value={texto}
          onChange={(e) => setTexto(e.target.value)}
          onKeyDown={(e) => {
            const exacto = resultados.data?.find((t) => t.codigo === texto.trim().toUpperCase() || t.serial?.toUpperCase() === texto.trim().toUpperCase());
            if (e.key === "Enter" && exacto) navegar(`/tecnico/tickets/${exacto.codigo}`);
          }}
        />
      </Campo>
      {texto.trim().length >= 3 && (
        <ul className="mt-3 divide-y divide-borde-suave" aria-live="polite">
          {resultados.data?.length === 0 && <li className="py-2 text-sm text-suave">Sin coincidencias en tus tickets.</li>}
          {resultados.data?.map((t) => (
            <li key={t.codigo}>
              <Link to={`/tecnico/tickets/${t.codigo}`} className="flex items-center gap-3 py-2 hover:text-acento-texto">
                <span className="codigo text-acento-texto">{t.codigo}</span>
                <span className="min-w-0 flex-1 truncate">{t.equipo}</span>
                <InsigniaEstado estado={t.estado} />
              </Link>
            </li>
          ))}
        </ul>
      )}
    </Panel>
  );
}

function TiempoRestante({ hasta }: { hasta: string }) {
  const [ahora, setAhora] = useState(Date.now());
  useEffect(() => {
    const id = window.setInterval(() => setAhora(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, []);
  const segundos = (new Date(hasta).getTime() - ahora) / 1000;
  return <span className="tabular">{segundos > 0 ? cuentaRegresiva(segundos) : "Expirada"}</span>;
}

export default function DashboardTecnico() {
  const { data: usuario } = useUsuarioActual();
  const consulta = useDashboardTecnico();
  const navegar = useNavigate();
  const d = consulta.data;
  return (
    <>
      <EncabezadoPagina
        migas="Panel de control"
        titulo={`${saludo()}, ${usuario?.nombres.split(" ")[0] ?? ""}.`}
        descripcion="Estos son tus servicios de hoy."
        accion={
          <Boton icono={PlusCircle} onClick={() => navegar("/tecnico/nuevo-ingreso")}>
            Nuevo ingreso
          </Boton>
        }
      />
      {consulta.error && <EstadoError error={consulta.error} alReintentar={() => void consulta.refetch()} />}
      <div className="flex flex-col gap-4">
        <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
          {(d?.contadores ?? []).map((c) => (
            <li key={c.estado}>
              <Link to={`/tecnico/tickets?estado=${c.estado}`} className="transicion block rounded-panel border border-borde bg-superficie p-4 shadow-panel hover:border-acento-foco">
                <span className="flex items-center gap-2 text-sm text-suave">
                  <PuntoEstado estado={c.estado} /> {NOMBRE_ESTADO[c.estado]}
                </span>
                <span className="mt-2 block text-kpi font-semibold text-titulo tabular">{c.total}</span>
              </Link>
            </li>
          ))}
          {!d && [0, 1, 2, 3, 4].map((i) => <Esqueleto key={i} className="h-24" />)}
        </ul>

        {d && d.confirmaciones.length > 0 && (
          <Panel titulo="Confirmaciones pendientes">
            <ul className="divide-y divide-borde-suave">
              {d.confirmaciones.map((c) => (
                <li key={c.id}>
                  <Link to={`/tecnico/nuevo-ingreso?confirmacion=${c.id}`} className="flex flex-wrap items-center gap-3 py-2 hover:text-acento-texto">
                    <Mail size={18} className="text-acento-texto" aria-hidden />
                    <span className="min-w-0 flex-1">
                      <span className="block font-medium text-titulo">{c.estado === "ACEPTADA" ? "El cliente aceptó: guarda el ingreso" : "Esperando confirmación del cliente"}</span>
                      <span className="block text-sm text-suave">
                        {c.cliente} · {c.correo}
                      </span>
                    </span>
                    {c.estado === "PENDIENTE" && (
                      <span className="text-sm text-suave">
                        Vence en <TiempoRestante hasta={c.fecha_expiracion} />
                      </span>
                    )}
                  </Link>
                </li>
              ))}
            </ul>
          </Panel>
        )}

        <div className="grid grid-cols-1 gap-4 xl:grid-cols-[2fr_1fr]">
          <Panel titulo="Mis tickets activos" accion={<Link to="/tecnico/tickets" className="inline-flex min-h-8 items-center text-sm font-medium text-acento-texto hover:underline">Ver todos</Link>} cuerpoClassName="p-3 md:p-0">
            {d ? <TablaTickets filas={d.activos} vacio="No tienes tickets activos" /> : <Esqueleto className="m-4 h-48" />}
          </Panel>
          <BusquedaRapida />
        </div>
      </div>
    </>
  );
}
