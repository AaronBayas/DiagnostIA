import { AlertTriangle, CheckCircle2, Info, LoaderCircle, RefreshCw, WifiOff, XCircle, type LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

import { Boton } from "./Boton";
import { cx } from "./cx";

type PanelProps = {
  titulo?: ReactNode;
  subtitulo?: ReactNode;
  accion?: ReactNode;
  children: ReactNode;
  className?: string;
  cuerpoClassName?: string;
  id?: string;
};

export function Panel({ titulo, subtitulo, accion, children, className, cuerpoClassName, id }: PanelProps) {
  return (
    <section id={id} className={cx("min-w-0 rounded-panel border border-borde bg-superficie shadow-panel", className)}>
      {(titulo || accion) && (
        <header className="flex flex-wrap items-start justify-between gap-3 border-b border-borde-suave px-5 py-4">
          <div className="min-w-0">
            {titulo && <h2 className="text-h2">{titulo}</h2>}
            {subtitulo && <p className="mt-0.5 text-sm text-suave">{subtitulo}</p>}
          </div>
          {accion && <div className="flex shrink-0 items-center gap-2">{accion}</div>}
        </header>
      )}
      <div className={cx("p-5", cuerpoClassName)}>{children}</div>
    </section>
  );
}

export function Kpi({ etiqueta, valor, detalle, icono: Icono }: { etiqueta: string; valor: ReactNode; detalle?: ReactNode; icono: LucideIcon }) {
  return (
    // Celular: fila compacta (icono, etiqueta y detalle, valor a la derecha). Desde md: tarjeta con el valor grande abajo.
    <div className="grid grid-cols-[auto_minmax(0,1fr)_auto] items-center gap-x-3 rounded-panel border border-borde bg-superficie px-4 py-3 shadow-panel md:grid-cols-[minmax(0,1fr)_auto] md:p-5">
      <span className="flex size-9 items-center justify-center rounded-boton bg-acento-suave text-acento-texto md:col-start-2 md:row-start-1">
        <Icono size={18} aria-hidden />
      </span>
      <div className="min-w-0 md:contents">
        <p className="eyebrow text-suave md:col-start-1 md:row-start-1">{etiqueta}</p>
        {detalle && <p className="mt-0.5 text-sm text-suave md:col-span-2 md:row-start-3 md:mt-1">{detalle}</p>}
      </div>
      <p className="text-h2 font-semibold text-titulo tabular md:col-span-2 md:row-start-2 md:mt-3 md:text-kpi">{valor}</p>
    </div>
  );
}

type TonoAlerta = "info" | "exito" | "advertencia" | "peligro";
const ALERTAS: Record<TonoAlerta, { clase: string; icono: LucideIcon }> = {
  info: { clase: "bg-info-fondo text-info border-info/25", icono: Info },
  exito: { clase: "bg-exito-fondo text-exito border-exito/25", icono: CheckCircle2 },
  advertencia: { clase: "bg-advertencia-fondo text-advertencia border-advertencia/25", icono: AlertTriangle },
  peligro: { clase: "bg-peligro-fondo text-peligro border-peligro/25", icono: XCircle },
};

export function Alerta({ tono = "info", titulo, children, accion, icono }: { tono?: TonoAlerta; titulo?: ReactNode; children?: ReactNode; accion?: ReactNode; icono?: LucideIcon }) {
  const { clase, icono: IconoBase } = ALERTAS[tono];
  const Icono = icono ?? IconoBase;
  return (
    <div role={tono === "peligro" ? "alert" : "status"} className={cx("flex gap-3 rounded-boton border px-4 py-3", clase)}>
      <Icono size={20} className="mt-px shrink-0" aria-hidden />
      <div className="min-w-0 flex-1">
        {titulo && <p className="font-semibold">{titulo}</p>}
        {children && <div className="text-base text-texto">{children}</div>}
        {accion && <div className="mt-2 flex flex-wrap gap-2">{accion}</div>}
      </div>
    </div>
  );
}

export function Esqueleto({ className }: { className?: string }) {
  return <div className={cx("animate-pulse rounded-campo bg-borde-suave", className)} aria-hidden />;
}

export function Cargando({ texto = "Cargando…" }: { texto?: string }) {
  return (
    <div role="status" className="flex items-center gap-2 py-6 text-suave">
      <LoaderCircle size={18} className="animate-spin" aria-hidden />
      {texto}
    </div>
  );
}

export function EstadoVacio({ icono: Icono, titulo, descripcion, accion }: { icono: LucideIcon; titulo: string; descripcion?: ReactNode; accion?: ReactNode }) {
  return (
    <div className="flex flex-col items-center gap-2 px-4 py-10 text-center">
      <span className="flex size-12 items-center justify-center rounded-full bg-superficie-2 text-suave">
        <Icono size={22} aria-hidden />
      </span>
      <p className="text-h3 font-semibold text-titulo">{titulo}</p>
      {descripcion && <p className="max-w-sm text-base text-suave">{descripcion}</p>}
      {accion && <div className="mt-2">{accion}</div>}
    </div>
  );
}

export function EstadoError({ error, alReintentar, accionExtra }: { error: unknown; alReintentar?: () => void; accionExtra?: ReactNode }) {
  const sinConexion = (error as { sinConexion?: boolean })?.sinConexion;
  return (
    <EstadoVacio
      icono={sinConexion ? WifiOff : AlertTriangle}
      titulo={sinConexion ? "Parece que no tienes conexión" : "Tuvimos un problema al consultar"}
      descripcion={sinConexion ? "Revisa tu conexión a internet e intenta de nuevo." : ((error as Error)?.message ?? undefined)}
      accion={
        <div className="flex flex-wrap justify-center gap-2">
          {alReintentar && (
            <Boton variante="secundario" icono={RefreshCw} onClick={alReintentar}>
              Reintentar
            </Boton>
          )}
          {accionExtra}
        </div>
      }
    />
  );
}

export function DatoFila({ etiqueta, children }: { etiqueta: string; children: ReactNode }) {
  return (
    <div className="grid grid-cols-[minmax(110px,40%)_1fr] gap-3 border-b border-borde-suave py-2 last:border-b-0">
      <dt className="text-sm text-suave">{etiqueta}</dt>
      <dd className="min-w-0 text-base break-words text-titulo">{children}</dd>
    </div>
  );
}

export function EncabezadoPagina({ migas, titulo, descripcion, accion }: { migas?: ReactNode; titulo: ReactNode; descripcion?: ReactNode; accion?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div className="min-w-0">
        {migas && <nav aria-label="Migas de pan" className="mb-1 text-sm text-suave">{migas}</nav>}
        <h1 className="text-h1">{titulo}</h1>
        {descripcion && <p className="mt-1 text-base text-suave">{descripcion}</p>}
      </div>
      {accion && <div className="flex flex-wrap items-center gap-2">{accion}</div>}
    </div>
  );
}
