/** Rendimiento de tecnicos en el dashboard del administrador: asignados, finalizados y atrasados por periodo. */

import { AlertTriangle, Check, ChevronDown, ChevronLeft, ChevronRight, ClipboardList } from "lucide-react";
import { useId, useRef, useState, type ReactNode } from "react";

import { useRendimiento } from "@/api/hooks";
import type { FilaRendimiento, PeriodoRendimiento, Rendimiento } from "@/api/tipos";
import { AreaDesplazable, Avatar, EstadoError, EstadoVacio, Esqueleto, Insignia, Panel, Tabla, cx } from "@/design-system";
import { fecha } from "@/lib/formato";

const PERIODOS: { id: PeriodoRendimiento; texto: string }[] = [
  { id: "dia", texto: "Día" },
  { id: "semana", texto: "Semana" },
  { id: "mes", texto: "Mes" },
];

const SERIES = [
  { clave: "asignados", texto: "Asignados", barra: "bg-diagnostico" },
  { clave: "finalizados", texto: "Finalizados", barra: "bg-listo" },
  { clave: "atrasados", texto: "Atrasados", barra: "bg-reparacion" },
] as const;

/** Tecnicos que se ven a la vez en la grafica y en la tabla; con mas, se desplazan. */
export const TECNICOS_VISIBLES = 4;

const NOMBRE_MES = ["Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio", "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"];

/** Hoy en Ecuador como AAAA-MM-DD. */
function hoyLocal(): string {
  return new Intl.DateTimeFormat("en-CA", { timeZone: "America/Guayaquil" }).format(new Date());
}

/** Mueve la fecha un periodo hacia atras o adelante; en meses, ajusta al ultimo dia si el mes es mas corto. */
export function moverPeriodo(periodo: PeriodoRendimiento, valor: string, paso: 1 | -1): string {
  const [a, m, d] = valor.split("-").map(Number);
  if (periodo === "mes") {
    const ultimo = new Date(Date.UTC(a, m - 1 + paso + 1, 0)).getUTCDate();
    return new Date(Date.UTC(a, m - 1 + paso, Math.min(d, ultimo))).toISOString().slice(0, 10);
  }
  const dias = periodo === "semana" ? 7 : 1;
  return new Date(Date.UTC(a, m - 1, d + paso * dias)).toISOString().slice(0, 10);
}

function etiquetaPeriodo(datos: Rendimiento): string {
  const fin = new Date(new Date(datos.hasta).getTime() - 1);
  if (datos.periodo === "dia") return fecha(datos.desde);
  if (datos.periodo === "mes") {
    const [anio, mes] = new Intl.DateTimeFormat("en-CA", { timeZone: "America/Guayaquil" }).format(new Date(datos.desde)).split("-");
    return `${NOMBRE_MES[Number(mes) - 1]} ${anio}`;
  }
  const [diaInicio, mesInicio, anioInicio] = fecha(datos.desde).split(" ");
  const [, mesFin, anioFin] = fecha(fin).split(" ");
  // "16 – 22 nov 2026"; si cruza de mes "30 nov – 6 dic 2026"; si cruza de año, ambas fechas completas
  const inicio = anioInicio !== anioFin ? fecha(datos.desde) : mesInicio !== mesFin ? `${diaInicio} ${mesInicio}` : diaInicio;
  return `${inicio} – ${fecha(fin)}`;
}

function variacion(valor: number): string {
  if (valor === 0) return "Sin cambios frente al período anterior";
  return `${valor > 0 ? "+" : ""}${valor} frente al período anterior`;
}

export function RendimientoTecnicos() {
  const [periodo, setPeriodo] = useState<PeriodoRendimiento>("semana");
  const [dia, setDia] = useState(hoyLocal);
  const [tecnico, setTecnico] = useState<number | null>(null);
  const consulta = useRendimiento(periodo, dia, tecnico);
  const datos = consulta.data;
  const siguiente = moverPeriodo(periodo, dia, 1);
  const enActual = !datos || new Date(datos.hasta) > new Date();

  const opciones = [{ valor: "", texto: "Todos los técnicos" }, ...(datos?.tecnicos_disponibles.map((t) => ({ valor: String(t.id), texto: t.nombre })) ?? [])];

  // Celular: cada filtro ocupa una fila completa; desde sm van en una sola fila
  const filtros = (
    <div className="flex flex-col gap-2 sm:flex-row sm:flex-wrap sm:items-center">
      <label className="sr-only" htmlFor="rendimiento-tecnico">
        Técnico
      </label>
      <div className="w-full sm:w-64">
        <SelectorTecnico id="rendimiento-tecnico" opciones={opciones} valor={tecnico === null ? "" : String(tecnico)} alCambiar={(v) => setTecnico(v ? Number(v) : null)} />
      </div>
      <div role="group" aria-label="Período" className="flex w-full overflow-hidden rounded-boton border border-borde sm:w-auto">
        {PERIODOS.map((p) => (
          <button
            key={p.id}
            type="button"
            aria-pressed={periodo === p.id}
            onClick={() => setPeriodo(p.id)}
            className={cx("transicion min-h-10 flex-1 border-r border-borde px-3 text-sm last:border-r-0 sm:flex-none", periodo === p.id ? "bg-acento font-semibold text-sobre-acento" : "bg-superficie text-titulo hover:bg-superficie-2")}
          >
            {p.texto}
          </button>
        ))}
      </div>
      <div className="flex w-full items-center justify-between gap-1 sm:w-auto">
        <button type="button" aria-label="Período anterior" onClick={() => setDia(moverPeriodo(periodo, dia, -1))} className="transicion inline-flex size-10 shrink-0 items-center justify-center rounded-boton border border-borde text-suave hover:bg-superficie-2">
          <ChevronLeft size={16} aria-hidden />
        </button>
        <span className="min-w-36 flex-1 text-center text-sm font-semibold text-titulo tabular" aria-live="polite">
          {datos ? etiquetaPeriodo(datos) : "…"}
        </span>
        <button
          type="button"
          aria-label="Período siguiente"
          disabled={enActual}
          onClick={() => setDia(siguiente > hoyLocal() ? hoyLocal() : siguiente)}
          className="transicion inline-flex size-10 shrink-0 items-center justify-center rounded-boton border border-borde text-suave hover:bg-superficie-2 disabled:cursor-not-allowed disabled:opacity-40"
        >
          <ChevronRight size={16} aria-hidden />
        </button>
      </div>
    </div>
  );

  return (
    <Panel titulo="Rendimiento de técnicos" subtitulo={tecnico === null ? "Asignados, finalizados y atrasados en el período" : `Datos de ${datos?.filas[0]?.nombre ?? "…"} en el período`}>
      {/* Los filtros van en el cuerpo y no en la cabecera para que en celular bajen de linea */}
      <div className="mb-5">{filtros}</div>
      {consulta.isLoading && <Esqueleto className="h-72" />}
      {consulta.error && <EstadoError error={consulta.error} alReintentar={() => void consulta.refetch()} />}
      {datos && <Contenido datos={datos} />}
    </Panel>
  );
}

type Opcion = { valor: string; texto: string };

/** Lista desplegable de solo clic (no se escribe): cada clic abre o cierra; Escape o clic fuera la cierran. */
function SelectorTecnico({ id, opciones, valor, alCambiar }: { id: string; opciones: Opcion[]; valor: string; alCambiar: (valor: string) => void }) {
  const [abierto, setAbierto] = useState(false);
  const [activo, setActivo] = useState(0);
  const listaId = useId();
  const contenedor = useRef<HTMLDivElement>(null);
  const seleccion = opciones.find((o) => o.valor === valor) ?? opciones[0];

  function abrir() {
    setActivo(Math.max(0, opciones.findIndex((o) => o.valor === valor)));
    setAbierto(true);
  }

  function elegir(opcion: Opcion) {
    alCambiar(opcion.valor);
    setAbierto(false);
  }

  return (
    <div
      ref={contenedor}
      className="relative"
      onBlur={(e) => {
        if (!contenedor.current?.contains(e.relatedTarget as Node)) setAbierto(false);
      }}
    >
      <button
        id={id}
        type="button"
        role="combobox"
        aria-haspopup="listbox"
        aria-expanded={abierto}
        aria-controls={listaId}
        aria-activedescendant={abierto ? `${listaId}-${activo}` : undefined}
        onClick={() => (abierto ? setAbierto(false) : abrir())}
        onKeyDown={(e) => {
          if (e.key === "Escape") {
            setAbierto(false);
          } else if (e.key === "ArrowDown" || e.key === "ArrowUp") {
            e.preventDefault();
            if (!abierto) return abrir();
            setActivo((a) => Math.min(Math.max(a + (e.key === "ArrowDown" ? 1 : -1), 0), opciones.length - 1));
          } else if (e.key === "Enter" && abierto && opciones[activo]) {
            e.preventDefault();
            elegir(opciones[activo]);
          }
        }}
        className="transicion flex h-10 w-full items-center justify-between gap-2 rounded-campo border border-borde bg-superficie pr-3 pl-3 text-left text-titulo hover:border-tenue focus:border-acento-foco focus:ring-2 focus:ring-acento-foco/30 focus:outline-none"
      >
        <span className="truncate">{seleccion?.texto}</span>
        <ChevronDown size={16} className={cx("shrink-0 text-suave transition-transform", abierto && "rotate-180")} aria-hidden />
      </button>
      {abierto && (
        <ul id={listaId} role="listbox" className="absolute z-30 mt-1 max-h-60 w-full overflow-auto rounded-campo border border-borde bg-superficie py-1 shadow-dialogo">
          {opciones.map((opcion, i) => (
            <li
              key={opcion.valor}
              id={`${listaId}-${i}`}
              role="option"
              aria-selected={opcion.valor === valor}
              tabIndex={-1}
              onMouseDown={(e) => e.preventDefault()}
              onMouseEnter={() => setActivo(i)}
              onClick={() => elegir(opcion)}
              className={cx("flex cursor-pointer items-center justify-between px-3 py-2 text-base", i === activo ? "bg-acento-suave text-titulo" : "text-texto")}
            >
              {opcion.texto}
              {opcion.valor === valor && <Check size={16} className="text-acento-texto" aria-hidden />}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

function Cifra({ etiqueta, valor, detalle }: { etiqueta: string; valor: string | number; detalle: string }) {
  return (
    // Celular: tres cifras compactas en una fila, sin la linea de detalle
    <div className="min-w-0 rounded-boton border border-borde-suave bg-superficie-2 px-3 py-2.5 sm:px-4 sm:py-3">
      <p className="truncate text-xs text-suave sm:text-sm">{etiqueta}</p>
      <p className="text-h2 font-semibold text-titulo tabular">{valor}</p>
      <p className="hidden text-sm text-suave sm:block">{detalle}</p>
    </div>
  );
}

function Contenido({ datos }: { datos: Rendimiento }) {
  const t = datos.total;
  const vacio = datos.filas.every((f) => f.asignados + f.finalizados + f.atrasados === 0);
  const maximo = Math.max(1, ...datos.filas.flatMap((f) => [f.asignados, f.finalizados, f.atrasados]));
  return (
    <div className="flex flex-col gap-5">
      <div className="grid grid-cols-3 gap-2 sm:gap-3">
        <Cifra etiqueta="Asignados" valor={t.asignados} detalle={variacion(datos.variacion_asignados)} />
        <Cifra etiqueta="Finalizados" valor={t.finalizados} detalle={t.asignados ? `${Math.round((100 * t.finalizados) / t.asignados)} % de los asignados` : "Sin asignados en el período"} />
        <Cifra etiqueta="Atrasados" valor={t.atrasados} detalle="Pasaron su fecha estimada" />
      </div>

      {vacio ? (
        <EstadoVacio icono={ClipboardList} titulo="Sin tickets en este período" />
      ) : (
        <>
          <div className="flex flex-wrap gap-4 text-sm text-texto" aria-hidden>
            {SERIES.map((s) => (
              <span key={s.clave} className="flex items-center gap-1.5">
                <span className={cx("size-3 rounded-sm", s.barra)} />
                {s.texto}
                {s.clave === "atrasados" && <AlertTriangle size={13} />}
              </span>
            ))}
          </div>
          <div>
            <AreaDesplazable
              etiqueta="Técnicos de la gráfica, desplazable"
              cantidad={datos.filas.length}
              visibles={TECNICOS_VISIBLES}
              aviso={`${datos.filas.length} técnicos · desliza la gráfica para ver los demás`}
            >
              <ul aria-label="Gráfica de rendimiento por técnico" className="flex flex-col gap-4">
                {datos.filas.map((f) => (
                  <BarrasTecnico key={f.id} fila={f} maximo={maximo} />
                ))}
              </ul>
            </AreaDesplazable>
          </div>
        </>
      )}

      <div>
        <Tabla
          filas={datos.filas}
          clave={(f) => f.id}
          desplazar={{ visibles: TECNICOS_VISIBLES, nombre: "técnicos" }}
          tarjeta={(f) => <TarjetaTecnico fila={f} />}
          columnas={[
            { id: "tecnico", titulo: "Técnico", className: CELDA, celda: (f) => f.nombre },
            { id: "asignados", titulo: "Asignados", className: CELDA, derecha: true, celda: (f) => f.asignados },
            { id: "finalizados", titulo: "Finalizados", className: CELDA, derecha: true, celda: (f) => f.finalizados },
            { id: "activos", titulo: "Activos ahora", className: CELDA, derecha: true, celda: (f) => f.activos },
            { id: "atrasados", titulo: "Atrasados", className: CELDA, derecha: true, celda: (f) => <Atrasados valor={f.atrasados} /> },
            { id: "cancelados", titulo: "Cancelados", className: CELDA, derecha: true, celda: (f) => f.cancelados },
          ]}
        />
      </div>
    </div>
  );
}

function Atrasados({ valor }: { valor: number }) {
  if (valor === 0) return <span>0</span>;
  return (
    <Insignia tono="peligro" conPunto={false}>
      <AlertTriangle size={12} aria-hidden /> {valor} {valor === 1 ? "atrasado" : "atrasados"}
    </Insignia>
  );
}

/** Menos margen entre columnas en tableta: con la barra lateral las seis columnas quedan justas. */
const CELDA = "px-2! xl:px-4!";

/** Cifras de un tecnico en celular, donde las seis columnas de la tabla no caben. */
function TarjetaTecnico({ fila }: { fila: FilaRendimiento }) {
  const cifras: { etiqueta: string; valor: ReactNode }[] = [
    { etiqueta: "Asignados", valor: fila.asignados },
    { etiqueta: "Finalizados", valor: fila.finalizados },
    { etiqueta: "Activos", valor: fila.activos },
    { etiqueta: "Atrasados", valor: fila.atrasados },
    { etiqueta: "Cancelados", valor: fila.cancelados },
  ];
  return (
    <>
      <p className="font-medium break-words text-titulo">{fila.nombre}</p>
      <dl className="mt-2 grid grid-cols-3 gap-x-1 gap-y-1.5 min-[480px]:grid-cols-5">
        {cifras.map((c) => (
          <div key={c.etiqueta} className="flex min-w-0 flex-col justify-between">
            <dt className="text-xs [overflow-wrap:anywhere] text-suave">{c.etiqueta}</dt>
            <dd className={cx("text-base font-semibold tabular", c.etiqueta === "Atrasados" && fila.atrasados > 0 ? "flex items-center gap-1 text-peligro" : "text-titulo")}>
              {c.etiqueta === "Atrasados" && fila.atrasados > 0 && <AlertTriangle size={14} aria-hidden />}
              {c.valor}
            </dd>
          </div>
        ))}
      </dl>
    </>
  );
}

function BarrasTecnico({ fila, maximo }: { fila: FilaRendimiento; maximo: number }) {
  const detalle = `${fila.nombre}: ${fila.asignados} asignados, ${fila.finalizados} finalizados, ${fila.atrasados} atrasados`;
  return (
    <li data-fila className="grid grid-cols-1 items-center gap-2 sm:grid-cols-[minmax(0,13rem)_minmax(0,1fr)] sm:gap-4" title={detalle}>
      <span className="flex min-w-0 items-center gap-2.5">
        <Avatar nombre={fila.nombre} foto={fila.foto_url} tamano={32} />
        <span className="flex min-w-0 flex-col">
          <span className="truncate font-medium text-titulo">{fila.nombre}</span>
          {/* Celular: lo que la grafica no muestra, en una linea (todas las cifras van en las tarjetas de abajo) */}
          <span className="text-xs text-suave md:hidden">
            {`${fila.activos} ${fila.activos === 1 ? "activo" : "activos"} · ${fila.cancelados} ${fila.cancelados === 1 ? "cancelado" : "cancelados"}`}
          </span>
        </span>
      </span>
      <span className="flex flex-col gap-0.5 border-l border-borde pl-0.5">
        {SERIES.map((s) => (
          <span key={s.clave} className="flex items-center gap-1.5">
            <span className={cx("block h-3 rounded-r-sm", s.barra)} style={{ width: `max(4px, ${(fila[s.clave] / maximo) * 85}%)` }} aria-hidden />
            <span className="text-sm font-semibold text-titulo tabular">
              <span aria-hidden>{fila[s.clave]}</span>
              <span className="sr-only">{`${s.texto}: ${fila[s.clave]}`}</span>
            </span>
          </span>
        ))}
      </span>
    </li>
  );
}
