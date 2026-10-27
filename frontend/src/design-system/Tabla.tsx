import { ChevronRight } from "lucide-react";
import type { ReactNode } from "react";

import { cx } from "./cx";

export type Columna<T> = { id: string; titulo: string; celda: (fila: T) => ReactNode; className?: string; derecha?: boolean };

type TablaProps<T> = {
  columnas: Columna<T>[];
  filas: T[];
  clave: (fila: T) => string | number;
  alAbrir?: (fila: T) => void;
  etiquetaFila?: (fila: T) => string;
  tarjeta?: (fila: T) => ReactNode;
  vacio?: ReactNode;
};

/** Tabla en escritorio y tarjetas en movil; filas clicables y operables con teclado. */
export function Tabla<T>({ columnas, filas, clave, alAbrir, etiquetaFila, tarjeta, vacio }: TablaProps<T>) {
  if (filas.length === 0 && vacio) return <>{vacio}</>;
  const teclado = (fila: T) => (e: React.KeyboardEvent) => {
    if (alAbrir && (e.key === "Enter" || e.key === " ")) {
      e.preventDefault();
      alAbrir(fila);
    }
  };
  return (
    <>
      <div className={cx("overflow-x-auto", tarjeta && "hidden md:block")}>
        <table className="w-full border-collapse text-left">
          <thead>
            <tr className="border-b border-borde">
              {columnas.map((c) => (
                <th key={c.id} scope="col" className={cx("eyebrow px-4 py-3 text-suave", c.derecha && "text-right", c.className)}>
                  {c.titulo}
                </th>
              ))}
              {alAbrir && <th aria-label="Abrir" className="w-10" />}
            </tr>
          </thead>
          <tbody>
            {filas.map((fila) => (
              <tr
                key={clave(fila)}
                tabIndex={alAbrir ? 0 : undefined}
                aria-label={alAbrir && etiquetaFila ? etiquetaFila(fila) : undefined}
                onClick={alAbrir ? () => alAbrir(fila) : undefined}
                onKeyDown={teclado(fila)}
                className={cx("border-b border-borde-suave last:border-b-0", alAbrir && "transicion cursor-pointer hover:bg-superficie-2 focus-visible:bg-superficie-2")}
              >
                {columnas.map((c) => (
                  <td key={c.id} className={cx("px-4 py-3 align-middle text-base", c.derecha && "text-right tabular", c.className)}>
                    {c.celda(fila)}
                  </td>
                ))}
                {alAbrir && (
                  <td className="pr-3 text-tenue">
                    <ChevronRight size={18} aria-hidden />
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {tarjeta && (
        <ul className="flex flex-col gap-2 md:hidden">
          {filas.map((fila) => (
            <li key={clave(fila)}>
              <div
                role={alAbrir ? "button" : undefined}
                tabIndex={alAbrir ? 0 : undefined}
                aria-label={alAbrir && etiquetaFila ? etiquetaFila(fila) : undefined}
                onClick={alAbrir ? () => alAbrir(fila) : undefined}
                onKeyDown={teclado(fila)}
                className="transicion rounded-boton border border-borde-suave bg-superficie p-3 hover:bg-superficie-2"
              >
                {tarjeta(fila)}
              </div>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
