import { ChevronLeft, ChevronRight, ClipboardList, FilterX, Search } from "lucide-react";
import { useEffect, useState } from "react";
import { useNavigate, useSearchParams } from "react-router";

import { useTecnicos, useTicketsAdmin } from "@/api/hooks";
import type { EstadoReparacion } from "@/api/tipos";
import { Avatar, Boton, BotonIcono, Campo, EncabezadoPagina, Entrada, EstadoError, EstadoVacio, Esqueleto, InsigniaEstado, Panel, Selector, Tabla } from "@/design-system";
import { NOMBRE_ESTADO } from "@/lib/estados";
import { fechaHora } from "@/lib/formato";

const ESTADOS = Object.keys(NOMBRE_ESTADO) as EstadoReparacion[];
const ESPERA_BUSQUEDA = 300;

/** Busca con 300 ms de espera y refleja los filtros en la URL. */
export function useBusquedaDiferida(valor: string, alCambiar: (v: string) => void) {
  const [texto, setTexto] = useState(valor);
  useEffect(() => setTexto(valor), [valor]);
  useEffect(() => {
    if (texto === valor) return;
    const id = window.setTimeout(() => alCambiar(texto), ESPERA_BUSQUEDA);
    return () => window.clearTimeout(id);
  }, [texto, valor, alCambiar]);
  return [texto, setTexto] as const;
}

export default function TicketsAdmin() {
  const [parametros, setParametros] = useSearchParams();
  const navegar = useNavigate();
  const filtros = {
    q: parametros.get("q") ?? "",
    estado: parametros.get("estado") ?? "",
    tecnico: parametros.get("tecnico") ?? "",
    desde: parametros.get("desde") ?? "",
    hasta: parametros.get("hasta") ?? "",
    pagina: Number(parametros.get("pagina") ?? 1),
  };
  const consulta = useTicketsAdmin(filtros);
  const tecnicos = useTecnicos();

  const cambiar = (clave: string, valor: string) => {
    const nuevos = new URLSearchParams(parametros);
    if (valor) nuevos.set(clave, valor);
    else nuevos.delete(clave);
    if (clave !== "pagina") nuevos.delete("pagina");
    setParametros(nuevos, { replace: true });
  };
  const [texto, setTexto] = useBusquedaDiferida(filtros.q, (v) => cambiar("q", v));
  const datos = consulta.data;
  const desde = datos && datos.total > 0 ? (datos.pagina - 1) * datos.tamano + 1 : 0;
  const hasta = datos ? Math.min(datos.pagina * datos.tamano, datos.total) : 0;
  const hayFiltros = [...parametros.keys()].some((k) => k !== "pagina");

  return (
    <>
      <EncabezadoPagina migas="Panel de control / Tickets" titulo="Tickets" descripcion="Todos los ingresos del taller, con su estado y técnico responsable." />
      <Panel cuerpoClassName="p-4">
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-[2fr_1fr_1fr_1fr_1fr_auto] xl:items-end">
          <Campo etiqueta="Buscar">
            <Entrada icono={<Search size={16} />} placeholder="Código, cliente, equipo o serial" value={texto} onChange={(e) => setTexto(e.target.value)} />
          </Campo>
          <Campo etiqueta="Estado">
            <Selector value={filtros.estado} onChange={(e) => cambiar("estado", e.target.value)}>
              <option value="">Todos</option>
              {ESTADOS.map((e) => (
                <option key={e} value={e}>
                  {NOMBRE_ESTADO[e]}
                </option>
              ))}
            </Selector>
          </Campo>
          <Campo etiqueta="Técnico">
            <Selector value={filtros.tecnico} onChange={(e) => cambiar("tecnico", e.target.value)}>
              <option value="">Todos</option>
              {tecnicos.data?.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.nombre_completo}
                </option>
              ))}
            </Selector>
          </Campo>
          <Campo etiqueta="Desde">
            <Entrada type="date" value={filtros.desde} max={filtros.hasta || undefined} onChange={(e) => cambiar("desde", e.target.value)} />
          </Campo>
          <Campo etiqueta="Hasta">
            <Entrada type="date" value={filtros.hasta} min={filtros.desde || undefined} onChange={(e) => cambiar("hasta", e.target.value)} />
          </Campo>
          <Boton variante="texto" icono={FilterX} disabled={!hayFiltros} onClick={() => setParametros({}, { replace: true })}>
            Limpiar filtros
          </Boton>
        </div>
      </Panel>

      <Panel className="mt-4" cuerpoClassName="p-3 md:p-0">
        {consulta.isLoading && <Esqueleto className="m-4 h-64" />}
        {consulta.error && <EstadoError error={consulta.error} alReintentar={() => void consulta.refetch()} />}
        {datos && (
          <Tabla
            filas={datos.elementos}
            clave={(t) => t.codigo}
            alAbrir={(t) => navegar(`/admin/tickets/${t.codigo}`, { state: { volver: `/admin/tickets?${parametros.toString()}` } })}
            etiquetaFila={(t) => `Abrir ticket ${t.codigo}`}
            vacio={<EstadoVacio icono={ClipboardList} titulo="No hay tickets con esos filtros" descripcion="Prueba con otro texto o limpia los filtros." />}
            columnas={[
              { id: "codigo", titulo: "Código", celda: (t) => <span className="codigo text-acento-texto">{t.codigo}</span> },
              { id: "cliente", titulo: "Cliente", celda: (t) => t.cliente },
              { id: "equipo", titulo: "Equipo", celda: (t) => t.equipo },
              {
                id: "tecnico",
                titulo: "Técnico",
                celda: (t) => (
                  <span className="flex items-center gap-2">
                    <Avatar nombre={t.tecnico.nombre} foto={t.tecnico.foto_url} tamano={28} />
                    {t.tecnico.nombre}
                  </span>
                ),
              },
              { id: "estado", titulo: "Estado", celda: (t) => <InsigniaEstado estado={t.estado} /> },
              { id: "fecha", titulo: "Fecha de ingreso", celda: (t) => <span className="text-sm text-suave">{fechaHora(t.fecha_ingreso)}</span> },
            ]}
            tarjeta={(t) => (
              <div className="flex flex-col gap-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="codigo text-acento-texto">{t.codigo}</span>
                  <InsigniaEstado estado={t.estado} />
                </div>
                <span className="text-titulo">{t.equipo}</span>
                <span className="text-sm text-suave">
                  {t.cliente} · {t.tecnico.nombre}
                </span>
                <span className="text-xs text-suave">{fechaHora(t.fecha_ingreso)}</span>
              </div>
            )}
          />
        )}
        {datos && datos.total > 0 && (
          <div className="flex items-center justify-between border-t border-borde-suave px-4 py-3">
            <p className="text-sm text-suave tabular">
              Mostrando {desde}–{hasta} de {datos.total}
            </p>
            <div className="flex gap-1">
              <BotonIcono icono={ChevronLeft} etiqueta="Página anterior" disabled={datos.pagina <= 1} onClick={() => cambiar("pagina", String(datos.pagina - 1))} />
              <BotonIcono icono={ChevronRight} etiqueta="Página siguiente" disabled={hasta >= datos.total} onClick={() => cambiar("pagina", String(datos.pagina + 1))} />
            </div>
          </div>
        )}
      </Panel>
    </>
  );
}
