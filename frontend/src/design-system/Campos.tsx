import { Check, ChevronDown, Search } from "lucide-react";
import {
  cloneElement,
  forwardRef,
  isValidElement,
  useId,
  useMemo,
  useRef,
  useState,
  type InputHTMLAttributes,
  type ReactElement,
  type ReactNode,
  type SelectHTMLAttributes,
  type TextareaHTMLAttributes,
} from "react";

import { cx } from "./cx";

const BASE_CONTROL =
  "transicion w-full rounded-campo border bg-superficie text-titulo placeholder:text-tenue " +
  "border-borde hover:border-tenue focus:border-acento-foco focus:outline-none focus:ring-2 focus:ring-acento-foco/30 " +
  "disabled:bg-superficie-2 disabled:text-suave read-only:bg-superficie-2";

type CampoProps = {
  etiqueta: string;
  ayuda?: ReactNode;
  error?: string;
  opcional?: boolean;
  className?: string;
  /** "lg" agranda la etiqueta para formularios destacados, como el inicio de sesion. */
  tamano?: "md" | "lg";
  children: ReactElement<Record<string, unknown>>;
};

/** Etiqueta, control, ayuda y error, enlazados por id y aria-describedby. */
export function Campo({ etiqueta, ayuda, error, opcional, className, tamano = "md", children }: CampoProps) {
  const id = useId();
  const idAyuda = `${id}-ayuda`;
  const idError = `${id}-error`;
  const describe = [ayuda ? idAyuda : null, error ? idError : null].filter(Boolean).join(" ") || undefined;
  const control = isValidElement(children)
    ? cloneElement(children, { id, "aria-describedby": describe, "aria-invalid": error ? true : undefined })
    : children;
  return (
    <div className={cx("flex flex-col", tamano === "lg" ? "gap-2" : "gap-1.5", className)}>
      <label
        htmlFor={id}
        className={cx("text-titulo", tamano === "lg" ? "text-h3 font-semibold" : "text-sm font-medium")}
      >
        {etiqueta}
        {opcional && <span className="font-normal text-suave"> (opcional)</span>}
      </label>
      {control}
      {ayuda && !error && (
        <p id={idAyuda} className="text-sm text-suave">
          {ayuda}
        </p>
      )}
      {error && (
        <p id={idError} role="alert" className="text-sm text-peligro">
          {error}
        </p>
      )}
    </div>
  );
}

type EntradaProps = InputHTMLAttributes<HTMLInputElement> & {
  prefijo?: ReactNode;
  icono?: ReactNode;
  sufijo?: ReactNode;
  /** "lg" (48 px) para formularios destacados, como el inicio de sesion. */
  tamano?: "md" | "lg";
};

export const Entrada = forwardRef<HTMLInputElement, EntradaProps>(function Entrada(
  { className, prefijo, icono, sufijo, tamano = "md", ...resto },
  ref,
) {
  const invalido = resto["aria-invalid"];
  const grande = tamano === "lg";
  return (
    <div className="relative flex items-center">
      {icono && <span className={cx("pointer-events-none absolute text-tenue", grande ? "left-4" : "left-3")}>{icono}</span>}
      {prefijo && <span className="pointer-events-none absolute left-3 text-suave tabular">{prefijo}</span>}
      <input
        ref={ref}
        className={cx(
          BASE_CONTROL,
          grande ? "h-12 px-4 text-h3" : "h-10 px-3",
          Boolean(icono || prefijo) && (grande ? "pl-12" : "pl-9"),
          Boolean(sufijo) && (grande ? "pr-12" : "pr-11"),
          invalido && "border-peligro",
          className,
        )}
        {...resto}
      />
      {sufijo && <span className={cx("absolute", grande ? "right-2" : "right-1")}>{sufijo}</span>}
    </div>
  );
});

export const AreaTexto = forwardRef<HTMLTextAreaElement, TextareaHTMLAttributes<HTMLTextAreaElement>>(function AreaTexto(
  { className, rows = 3, ...resto },
  ref,
) {
  return (
    <textarea
      ref={ref}
      rows={rows}
      className={cx(BASE_CONTROL, "px-3 py-2", resto["aria-invalid"] && "border-peligro", className)}
      {...resto}
    />
  );
});

export const Selector = forwardRef<HTMLSelectElement, SelectHTMLAttributes<HTMLSelectElement>>(function Selector(
  { className, children, ...resto },
  ref,
) {
  return (
    <div className="relative">
      <select
        ref={ref}
        className={cx(BASE_CONTROL, "h-10 appearance-none pr-9 pl-3", resto["aria-invalid"] && "border-peligro", className)}
        {...resto}
      >
        {children}
      </select>
      <ChevronDown size={16} className="pointer-events-none absolute top-3 right-3 text-suave" aria-hidden />
    </div>
  );
});

type Opcion = { valor: string; texto: string };

type SelectorBuscableProps = {
  id?: string;
  opciones: Opcion[];
  valor: string;
  alCambiar: (valor: string) => void;
  marcador?: string;
  deshabilitado?: boolean;
  "aria-invalid"?: boolean;
  "aria-describedby"?: string;
};

/** Combobox accesible con filtro (Select con buscador). */
export function SelectorBuscable({ id, opciones, valor, alCambiar, marcador = "Buscar…", deshabilitado, ...aria }: SelectorBuscableProps) {
  const [abierto, setAbierto] = useState(false);
  const [texto, setTexto] = useState("");
  const [activo, setActivo] = useState(0);
  const listaId = useId();
  const contenedor = useRef<HTMLDivElement>(null);
  const seleccion = opciones.find((o) => o.valor === valor);
  const filtradas = useMemo(
    () => opciones.filter((o) => o.texto.toLowerCase().includes(texto.trim().toLowerCase())),
    [opciones, texto],
  );

  function elegir(opcion: Opcion) {
    alCambiar(opcion.valor);
    setTexto("");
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
      <Search size={16} className="pointer-events-none absolute top-3 left-3 text-tenue" aria-hidden />
      <input
        id={id}
        role="combobox"
        aria-expanded={abierto}
        aria-controls={listaId}
        aria-autocomplete="list"
        aria-activedescendant={abierto && filtradas[activo] ? `${listaId}-${activo}` : undefined}
        disabled={deshabilitado}
        className={cx(BASE_CONTROL, "h-10 pr-9 pl-9", aria["aria-invalid"] && "border-peligro")}
        placeholder={seleccion?.texto ?? marcador}
        value={abierto ? texto : (seleccion?.texto ?? "")}
        onFocus={() => {
          setAbierto(true);
          setActivo(0);
        }}
        onChange={(e) => {
          setTexto(e.target.value);
          setAbierto(true);
          setActivo(0);
        }}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown") {
            e.preventDefault();
            setAbierto(true);
            setActivo((a) => Math.min(a + 1, filtradas.length - 1));
          } else if (e.key === "ArrowUp") {
            e.preventDefault();
            setActivo((a) => Math.max(a - 1, 0));
          } else if (e.key === "Enter" && abierto && filtradas[activo]) {
            e.preventDefault();
            elegir(filtradas[activo]);
          } else if (e.key === "Escape") {
            setAbierto(false);
          }
        }}
        {...aria}
      />
      <ChevronDown size={16} className="pointer-events-none absolute top-3 right-3 text-suave" aria-hidden />
      {abierto && (
        <ul
          id={listaId}
          role="listbox"
          className="absolute z-30 mt-1 max-h-60 w-full overflow-auto rounded-campo border border-borde bg-superficie py-1 shadow-dialogo"
        >
          {filtradas.length === 0 && <li className="px-3 py-2 text-sm text-suave">Sin resultados</li>}
          {filtradas.map((opcion, i) => (
            <li
              key={opcion.valor}
              id={`${listaId}-${i}`}
              role="option"
              aria-selected={opcion.valor === valor}
              tabIndex={-1}
              onMouseDown={(e) => e.preventDefault()}
              onClick={() => elegir(opcion)}
              className={cx(
                "flex cursor-pointer items-center justify-between px-3 py-2 text-base",
                i === activo ? "bg-acento-suave text-titulo" : "text-texto",
              )}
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

type CasillaProps = Omit<InputHTMLAttributes<HTMLInputElement>, "type"> & { etiqueta: ReactNode; descripcion?: ReactNode };

export const Casilla = forwardRef<HTMLInputElement, CasillaProps>(function Casilla({ etiqueta, descripcion, className, ...resto }, ref) {
  const id = useId();
  return (
    <label htmlFor={resto.id ?? id} className={cx("flex cursor-pointer items-start gap-2.5", className)}>
      <input
        ref={ref}
        id={resto.id ?? id}
        type="checkbox"
        className="mt-0.5 size-[18px] shrink-0 cursor-pointer rounded-[4px] border-borde accent-[var(--dg-acento)]"
        {...resto}
      />
      <span className="flex flex-col">
        <span className="text-base text-titulo">{etiqueta}</span>
        {descripcion && <span className="text-sm text-suave">{descripcion}</span>}
      </span>
    </label>
  );
});

type InterruptorProps = { activo: boolean; alCambiar: (activo: boolean) => void; etiqueta: string; deshabilitado?: boolean };

export function Interruptor({ activo, alCambiar, etiqueta, deshabilitado }: InterruptorProps) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={activo}
      aria-label={etiqueta}
      disabled={deshabilitado}
      onClick={() => alCambiar(!activo)}
      className={cx(
        "transicion relative inline-flex h-6 w-11 shrink-0 items-center rounded-full border",
        activo ? "border-transparent bg-exito" : "border-borde bg-superficie-2",
        "disabled:opacity-50",
      )}
    >
      <span
        className={cx(
          "inline-block size-4.5 rounded-full bg-white shadow-panel transition-transform",
          activo ? "translate-x-5.5" : "translate-x-0.5",
        )}
      />
    </button>
  );
}

/** Monto en dolares: acepta "10", "10,50" o "10.50" con hasta dos decimales. */
export const EntradaDinero = forwardRef<HTMLInputElement, InputHTMLAttributes<HTMLInputElement>>(function EntradaDinero(props, ref) {
  return <Entrada ref={ref} inputMode="decimal" prefijo="$" autoComplete="off" className="text-right tabular" {...props} />;
});
