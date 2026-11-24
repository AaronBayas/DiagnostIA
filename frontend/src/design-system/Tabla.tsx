import { ChevronRight } from "lucide-react";
import type { ReactNode } from "react";

import { AreaDesplazable } from "./AreaDesplazable";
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
  /** Con mas filas que `visibles`, la tabla (y sus tarjetas) se desplaza y el encabezado queda fijo. `nombre`: que se lista. */
  desplazar?: { visibles: number; nombre: string };
};

/** Tabla en escritorio y tarjetas en movil; filas clicables y operables con teclado. */
export function Tabla<T>({ columnas, filas, clave, alAbrir, etiquetaFila, tarjeta, vacio, desplazar }: TablaProps<T>) {
  if (filas.length === 0 && vacio) return <>{vacio}</>;
  const teclado = (fila: T) => (e: React.KeyboardEvent) => {
    if (alAbrir && (e.key === "Enter" || e.key === " ")) {
      e.preventDefault();
      alAbrir(fila);
    }
  };
  const visibles = desplazar?.visibles ?? Infinity;
  const fija = filas.length > visibles;
  const zona = (forma: "tabla" | "lista") => ({
    cantidad: filas.length,
    visibles,
    etiqueta: `${forma === "tabla" ? "Tabla" : "Lista"} de ${desplazar?.nombre ?? ""}, desplazable`,
    aviso: `${filas.length} ${desplazar?.nombre ?? ""} · desliza la ${forma} para ver los demás`,
  });
  return (
    <>
      <div className={cx(tarjeta && "hidden md:block")}>
        <AreaDesplazable {...zona("tabla")} className="overflow-x-auto">
          <table className="w-full border-collapse text-left">
            <thead>
              <tr className="border-b border-borde">
                {columnas.map((c) => (
                  <th key={c.id} scope="col" className={cx("eyebrow px-4 py-3 text-suave", c.derecha && "text-right", fija && "sticky top-0 z-10 bg-superficie shadow-[inset_0_-1px_0_var(--color-borde)]", c.className)}>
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
                  data-fila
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
        </AreaDesplazable>
      </div>
      {tarjeta && (
        <div className="md:hidden">
          <AreaDesplazable {...zona("lista")}>
          <ul className="flex flex-col gap-2">
            {filas.map((fila) => (
              <li key={clave(fila)} data-fila>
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
          </AreaDesplazable>
        </div>
      )}
    </>
  );
}
