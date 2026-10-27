import type { ReactNode } from "react";

import type { EstadoOrden, EstadoReparacion } from "@/api/tipos";
import { COLOR_ESTADO, NOMBRE_ESTADO, NOMBRE_ORDEN, TONO_ORDEN } from "@/lib/estados";

import { cx } from "./cx";

export type Tono = "neutro" | "info" | "exito" | "peligro" | "advertencia" | "acento";

const TONOS: Record<Tono, { caja: string; punto: string }> = {
  neutro: { caja: "bg-recibido-fondo text-recibido", punto: "bg-recibido" },
  info: { caja: "bg-info-fondo text-info", punto: "bg-info" },
  exito: { caja: "bg-exito-fondo text-exito", punto: "bg-exito" },
  peligro: { caja: "bg-peligro-fondo text-peligro", punto: "bg-peligro" },
  advertencia: { caja: "bg-advertencia-fondo text-advertencia", punto: "bg-advertencia" },
  acento: { caja: "bg-acento-suave text-acento-texto", punto: "bg-acento" },
};

const CAJA = "inline-flex items-center gap-1.5 rounded-campo px-2 py-0.5 text-xs font-semibold whitespace-nowrap";

export function Insignia({ tono = "neutro", conPunto = true, children }: { tono?: Tono; conPunto?: boolean; children: ReactNode }) {
  return (
    <span className={cx(CAJA, TONOS[tono].caja)}>
      {conPunto && <span className={cx("size-1.5 rounded-full", TONOS[tono].punto)} aria-hidden />}
      {children}
    </span>
  );
}

export function InsigniaEstado({ estado }: { estado: EstadoReparacion }) {
  const color = COLOR_ESTADO[estado];
  return (
    <span className={cx(CAJA, color.fondo, color.texto)}>
      <span className={cx("size-1.5 rounded-full", color.punto)} aria-hidden />
      {NOMBRE_ESTADO[estado]}
    </span>
  );
}

export function InsigniaOrden({ estado }: { estado: EstadoOrden }) {
  return <Insignia tono={TONO_ORDEN[estado]}>{NOMBRE_ORDEN[estado]}</Insignia>;
}

export function Etiqueta({ children }: { children: ReactNode }) {
  return (
    <span className="inline-flex items-center rounded-campo border border-borde bg-superficie-2 px-2 py-0.5 text-xs font-medium text-texto">
      {children}
    </span>
  );
}

export function PuntoEstado({ estado }: { estado: EstadoReparacion }) {
  return <span className={cx("inline-block size-2 rounded-full", COLOR_ESTADO[estado].punto)} aria-hidden />;
}
