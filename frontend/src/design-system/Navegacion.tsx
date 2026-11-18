import { Check, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { NavLink, useLocation } from "react-router";

import type { Etapa, EstadoReparacion } from "@/api/tipos";
import { COLOR_ESTADO, NOMBRE_ESTADO } from "@/lib/estados";
import { fecha, fechaHora } from "@/lib/formato";

import { cx } from "./cx";

export type Pestana = { id: string; texto: string; contador?: number };

/** Pestanas con la pestana activa en la URL. En pantallas estrechas se desplazan a lo ancho: un degradado
 *  en el borde avisa que hay mas pestanas y la activa se desplaza sola hasta quedar visible. */
export function Pestanas({ pestanas, base, etiqueta }: { pestanas: Pestana[]; base: string; etiqueta: string }) {
  const contenedor = useRef<HTMLElement | null>(null);
  const [bordes, setBordes] = useState({ izquierda: false, derecha: false });
  const { pathname } = useLocation();

  const medir = useCallback(() => {
    const el = contenedor.current;
    if (!el) return;
    setBordes({ izquierda: el.scrollLeft > 4, derecha: el.scrollLeft + el.clientWidth < el.scrollWidth - 4 });
  }, []);

  useEffect(() => {
    const el = contenedor.current;
    el?.querySelector<HTMLElement>('[aria-current="page"]')?.scrollIntoView({ block: "nearest", inline: "nearest" });
    medir();
    window.addEventListener("resize", medir);
    return () => window.removeEventListener("resize", medir);
  }, [pathname, medir]);

  return (
    <div className="relative -mx-1">
      <nav ref={contenedor} aria-label={etiqueta} onScroll={medir} className="overflow-x-auto border-b border-borde [scrollbar-width:none] [&::-webkit-scrollbar]:hidden">
        <ul className="flex min-w-max gap-1 px-1">
          {pestanas.map((p) => (
            <li key={p.id}>
              <NavLink
                to={`${base}/${p.id}`}
                replace
                className={({ isActive }) =>
                  cx(
                    "transicion -mb-px inline-flex h-11 items-center gap-2 border-b-2 px-3 text-base font-medium whitespace-nowrap",
                    isActive ? "border-acento text-titulo" : "border-transparent text-suave hover:text-titulo",
                  )
                }
              >
                {p.texto}
                {p.contador ? <span className="rounded-full bg-superficie-2 px-1.5 text-xs tabular text-suave">{p.contador}</span> : null}
              </NavLink>
            </li>
          ))}
        </ul>
      </nav>
      <span aria-hidden className={cx("pointer-events-none absolute inset-y-0 left-0 w-8 bg-gradient-to-r from-fondo to-transparent transition-opacity", bordes.izquierda ? "opacity-100" : "opacity-0")} />
      <span aria-hidden className={cx("pointer-events-none absolute inset-y-0 right-0 w-8 bg-gradient-to-l from-fondo to-transparent transition-opacity", bordes.derecha ? "opacity-100" : "opacity-0")} />
    </div>
  );
}

/** Stepper horizontal del personal: 5 etapas, fecha real o estimada, linea entre circulos. */
export function Stepper({ etapas, actual }: { etapas: Etapa[]; actual: EstadoReparacion }) {
  const normales = etapas.filter((e) => e.estado !== "CANCELADO");
  const cancelacion = etapas.find((e) => e.estado === "CANCELADO");
  // En un ticket cancelado, la primera etapa no cumplida se marca en rojo con la fecha de la cancelacion
  const indiceCancelado = cancelacion ? normales.findIndex((e) => !e.fecha_real) : -1;
  return (
    <ol className="grid grid-cols-5" aria-label="Progreso de la reparación">
      {normales.map((etapa, i) => {
        const cumplida = Boolean(etapa.fecha_real);
        const esActual = etapa.estado === actual;
        const esCancelada = i === indiceCancelado;
        const fechaVisible = esCancelada ? cancelacion?.fecha_real : (etapa.fecha_real ?? etapa.fecha_estimada);
        return (
          <li key={etapa.estado} className="relative flex flex-col items-center text-center" aria-current={esActual ? "step" : undefined}>
            {i > 0 && (
              <span
                aria-hidden
                className={cx("absolute top-4 h-0.5", cumplida ? "bg-acento" : esCancelada ? "bg-cancelado" : "bg-borde")}
                style={{ left: "calc(-50% + 1.25rem)", right: "calc(50% + 1.25rem)" }}
              />
            )}
            <span
              className={cx(
                "relative z-10 flex size-8 items-center justify-center rounded-full border-2 text-sm font-semibold",
                esCancelada && "border-cancelado bg-cancelado text-white",
                !esCancelada && cumplida && "border-acento bg-acento text-sobre-acento",
                !esCancelada && !cumplida && esActual && "border-acento bg-superficie text-acento-texto",
                !esCancelada && !cumplida && !esActual && "border-borde bg-superficie text-suave",
              )}
            >
              {esCancelada ? <X size={16} aria-hidden /> : cumplida ? <Check size={16} aria-hidden /> : i + 1}
            </span>
            {/* En celular solo se lee la etapa actual (o la cancelada): cinco nombres no caben y se montaban */}
            <span
              className={cx(
                "mt-2 text-sm font-medium",
                esActual || esCancelada ? "whitespace-nowrap sm:whitespace-normal" : "sr-only sm:not-sr-only",
                esCancelada ? "text-cancelado" : cumplida || esActual ? "text-titulo" : "text-suave",
              )}
            >
              {esCancelada ? "Cancelado" : NOMBRE_ESTADO[etapa.estado]}
            </span>
            <span className="mt-0.5 hidden text-xs text-suave sm:block">
              {fechaVisible ? `${!esCancelada && !cumplida ? "Est. " : ""}${fecha(fechaVisible)}` : ""}
            </span>
          </li>
        );
      })}
    </ol>
  );
}

type ItemLinea = { id: string; titulo: ReactNode; detalle?: ReactNode; estado: "cumplida" | "actual" | "futura" | "cancelada"; icono?: ReactNode };

/** Linea de tiempo vertical (portal del cliente e historial). */
export function LineaTiempo({ elementos }: { elementos: ItemLinea[] }) {
  return (
    <ol className="relative">
      {elementos.map((e, i) => (
        <li key={e.id} className="relative flex gap-4 pb-6 last:pb-0">
          {i < elementos.length - 1 && (
            <span aria-hidden className={cx("absolute top-8 left-[15px] h-[calc(100%-2rem)] w-0.5", e.estado === "cumplida" ? "bg-acento" : "bg-borde")} />
          )}
          <span
            className={cx(
              "relative z-10 flex size-8 shrink-0 items-center justify-center rounded-full border-2",
              e.estado === "cumplida" && "border-acento bg-acento text-sobre-acento",
              e.estado === "actual" && "border-acento bg-acento-suave text-acento-texto",
              e.estado === "futura" && "border-borde bg-superficie text-suave",
              e.estado === "cancelada" && "border-cancelado bg-cancelado text-white",
            )}
          >
            {e.icono ?? (e.estado === "cumplida" ? <Check size={16} aria-hidden /> : e.estado === "cancelada" ? <X size={16} aria-hidden /> : <span className="size-2 rounded-full bg-current" />)}
          </span>
          <div className="min-w-0 pt-1">
            <p className={cx("text-base font-semibold", e.estado === "futura" ? "text-suave" : "text-titulo")}>{e.titulo}</p>
            {e.detalle && <div className="mt-0.5 text-sm text-suave">{e.detalle}</div>}
          </div>
        </li>
      ))}
    </ol>
  );
}

export function textoEtapa(e: Etapa): string {
  return e.fecha_real ? fechaHora(e.fecha_real) : e.fecha_estimada ? `Estimado: ${fechaHora(e.fecha_estimada)}` : "";
}

export { COLOR_ESTADO };
