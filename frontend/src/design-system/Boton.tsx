import { LoaderCircle, type LucideIcon } from "lucide-react";
import { forwardRef, type ButtonHTMLAttributes, type ReactNode } from "react";

import { cx } from "./cx";

type Variante = "principal" | "secundario" | "texto" | "peligro";
type Tamano = "sm" | "md" | "lg";

const VARIANTES: Record<Variante, string> = {
  principal: "bg-acento text-sobre-acento hover:bg-acento-hover shadow-boton border border-transparent",
  secundario: "bg-superficie text-titulo border border-borde hover:bg-superficie-2",
  texto: "bg-transparent text-acento-texto hover:bg-acento-suave border border-transparent",
  peligro: "bg-peligro text-white hover:opacity-90 border border-transparent",
};

const TAMANOS: Record<Tamano, string> = {
  sm: "h-8 px-3 text-sm gap-1.5",
  md: "h-10 px-4 text-base gap-2",
  lg: "h-12 px-5 text-base gap-2",
};

export type BotonProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  variante?: Variante;
  tamano?: Tamano;
  icono?: LucideIcon;
  iconoDerecha?: LucideIcon;
  cargando?: boolean;
  bloque?: boolean;
  children: ReactNode;
};

export const Boton = forwardRef<HTMLButtonElement, BotonProps>(function Boton(
  { variante = "principal", tamano = "md", icono: Icono, iconoDerecha: IconoDerecha, cargando, bloque, className, disabled, children, type, ...resto },
  ref,
) {
  const tamanoIcono = tamano === "sm" ? 16 : 18;
  return (
    <button
      ref={ref}
      type={type ?? "button"}
      disabled={disabled || cargando}
      aria-busy={cargando || undefined}
      className={cx(
        "transicion inline-flex shrink-0 items-center justify-center rounded-boton font-medium whitespace-nowrap",
        "disabled:opacity-55 disabled:shadow-none",
        VARIANTES[variante],
        TAMANOS[tamano],
        bloque && "w-full",
        className,
      )}
      {...resto}
    >
      {cargando ? (
        <LoaderCircle size={tamanoIcono} className="animate-spin" aria-hidden />
      ) : (
        Icono && <Icono size={tamanoIcono} aria-hidden />
      )}
      <span>{children}</span>
      {IconoDerecha && !cargando && <IconoDerecha size={tamanoIcono} aria-hidden />}
    </button>
  );
});

type BotonIconoProps = ButtonHTMLAttributes<HTMLButtonElement> & {
  icono: LucideIcon;
  etiqueta: string;
  tono?: "neutro" | "peligro" | "barra";
  tamano?: "sm" | "md";
};

/** Boton con solo icono: el aria-label es obligatorio (RNF-13). */
export const BotonIcono = forwardRef<HTMLButtonElement, BotonIconoProps>(function BotonIcono(
  { icono: Icono, etiqueta, tono = "neutro", tamano = "md", className, type, ...resto },
  ref,
) {
  return (
    <button
      ref={ref}
      type={type ?? "button"}
      aria-label={etiqueta}
      title={etiqueta}
      className={cx(
        "transicion inline-flex items-center justify-center rounded-boton disabled:opacity-50",
        tamano === "sm" ? "size-8" : "size-10",
        tono === "peligro" && "text-peligro hover:bg-peligro-fondo",
        tono === "neutro" && "text-suave hover:bg-superficie-2 hover:text-titulo",
        tono === "barra" && "text-white/80 hover:bg-white/10 hover:text-white",
        className,
      )}
      {...resto}
    >
      <Icono size={tamano === "sm" ? 16 : 20} aria-hidden />
    </button>
  );
});
