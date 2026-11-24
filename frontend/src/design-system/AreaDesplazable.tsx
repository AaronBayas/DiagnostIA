import { useLayoutEffect, useRef, useState, type ReactNode } from "react";

import { cx } from "./cx";

type Props = {
  /** Nombre accesible de la zona cuando se desplaza. */
  etiqueta: string;
  cantidad: number;
  visibles: number;
  /** Texto bajo la zona cuando se desplaza: en celular la barra de scroll suele estar oculta. */
  aviso: string;
  className?: string;
  /** Un solo elemento (lista o tabla) cuyas filas llevan `data-fila`. */
  children: ReactNode;
};

/** Con mas de `visibles` filas se ven exactamente esas y el resto se alcanza con scroll; con menos, no cambia nada.
 *  El alto se mide y no es fijo: cada fila mide distinto en celular y escritorio, y cambia con el tamano de letra. */
export function AreaDesplazable({ etiqueta, cantidad, visibles, aviso, className, children }: Props) {
  const area = useRef<HTMLDivElement>(null);
  const [alto, setAlto] = useState<number>();
  const activa = cantidad > visibles;

  useLayoutEffect(() => {
    const el = area.current;
    const contenido = el?.firstElementChild;
    if (!activa || !el || !contenido) return;
    const medir = () => {
      const ultima = contenido.querySelectorAll("[data-fila]")[visibles - 1];
      const medida = ultima ? ultima.getBoundingClientRect().bottom - contenido.getBoundingClientRect().top : 0;
      // 0: esta oculta en este ancho (tabla o tarjetas); se vuelve a medir al mostrarse.
      // Se suma la barra horizontal, si la hay, para que no tape la ultima fila
      if (medida > 0) setAlto(Math.ceil(medida) + (el.offsetHeight - el.clientHeight));
    };
    medir();
    if (typeof ResizeObserver === "undefined") return;
    // Se observa el contenido y no la zona: su tamano no depende del alto que se fija aqui
    const observador = new ResizeObserver(medir);
    observador.observe(contenido);
    return () => observador.disconnect();
  }, [activa, visibles]);

  return (
    <>
      {/* relative: los textos sr-only son absolutos y, sin esta referencia, alargarian la pagina fuera del scroll.
          tabIndex: se desplaza tambien con el teclado. Al llegar al final sigue el scroll de la pagina (no la bloquea en celular) */}
      <div
        ref={area}
        role={activa ? "region" : undefined}
        aria-label={activa ? etiqueta : undefined}
        tabIndex={activa ? 0 : undefined}
        style={activa ? { maxHeight: alto } : undefined}
        className={cx(className, activa && "relative overflow-y-auto pr-2 [scrollbar-gutter:stable] [scrollbar-width:thin]")}
      >
        {children}
      </div>
      {activa && <p className="mt-2 text-center text-xs text-suave">{aviso}</p>}
    </>
  );
}
