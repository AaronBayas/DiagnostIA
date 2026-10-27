import { X } from "lucide-react";
import { useEffect, useId, useRef, type ReactNode } from "react";
import { createPortal } from "react-dom";

import { Boton } from "./Boton";
import { BotonIcono } from "./Boton";
import { cx } from "./cx";

const ENFOCABLES = 'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

/** Atrapa el foco dentro del contenedor, cierra con Escape y devuelve el foco al cerrar (RNF-13). */
function useFocoAtrapado(abierto: boolean, alCerrar: () => void) {
  const ref = useRef<HTMLDivElement>(null);
  const cerrar = useRef(alCerrar);
  cerrar.current = alCerrar;
  useEffect(() => {
    if (!abierto) return;
    const anterior = document.activeElement as HTMLElement | null;
    const nodo = ref.current;
    const primero = nodo?.querySelector<HTMLElement>("[data-autofocus]") ?? nodo?.querySelector<HTMLElement>(ENFOCABLES);
    (primero ?? nodo)?.focus();
    const alTeclear = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.stopPropagation();
        cerrar.current();
      }
      if (e.key !== "Tab" || !nodo) return;
      const elementos = Array.from(nodo.querySelectorAll<HTMLElement>(ENFOCABLES));
      if (elementos.length === 0) return;
      const [inicio, fin] = [elementos[0], elementos[elementos.length - 1]];
      if (e.shiftKey && document.activeElement === inicio) {
        e.preventDefault();
        fin.focus();
      } else if (!e.shiftKey && document.activeElement === fin) {
        e.preventDefault();
        inicio.focus();
      }
    };
    document.addEventListener("keydown", alTeclear);
    const desbordamiento = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", alTeclear);
      document.body.style.overflow = desbordamiento;
      anterior?.focus?.();
    };
  }, [abierto]);
  return ref;
}

type ModalProps = {
  abierto: boolean;
  alCerrar: () => void;
  titulo: ReactNode;
  descripcion?: ReactNode;
  children?: ReactNode;
  pie?: ReactNode;
  ancho?: "sm" | "md" | "lg";
};

export function Modal({ abierto, alCerrar, titulo, descripcion, children, pie, ancho = "md" }: ModalProps) {
  const ref = useFocoAtrapado(abierto, alCerrar);
  const idTitulo = useId();
  const idDescripcion = useId();
  if (!abierto) return null;
  return createPortal(
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-[rgb(13_23_38/0.55)] p-0 sm:items-center sm:p-4" onMouseDown={(e) => e.target === e.currentTarget && alCerrar()}>
      <div
        ref={ref}
        role="dialog"
        aria-modal="true"
        aria-labelledby={idTitulo}
        aria-describedby={descripcion ? idDescripcion : undefined}
        tabIndex={-1}
        className={cx(
          "dg-dialogo flex max-h-[92vh] w-full flex-col rounded-t-dialogo border border-borde bg-superficie shadow-dialogo sm:rounded-dialogo",
          ancho === "sm" && "sm:max-w-md",
          ancho === "md" && "sm:max-w-xl",
          ancho === "lg" && "sm:max-w-3xl",
        )}
      >
        <header className="flex items-start justify-between gap-4 border-b border-borde-suave px-5 py-4">
          <div>
            <h2 id={idTitulo} className="text-h2">
              {titulo}
            </h2>
            {descripcion && (
              <p id={idDescripcion} className="mt-1 text-base text-suave">
                {descripcion}
              </p>
            )}
          </div>
          <BotonIcono icono={X} etiqueta="Cerrar" onClick={alCerrar} tamano="sm" />
        </header>
        {children && <div className="overflow-y-auto px-5 py-4">{children}</div>}
        {pie && <footer className="flex flex-wrap justify-end gap-2 border-t border-borde-suave px-5 py-4">{pie}</footer>}
      </div>
    </div>,
    document.body,
  );
}

type ConfirmarProps = {
  abierto: boolean;
  alCerrar: () => void;
  alConfirmar: () => void;
  titulo: string;
  children?: ReactNode;
  textoConfirmar: string;
  textoCancelar?: string;
  peligro?: boolean;
  cargando?: boolean;
};

export function DialogoConfirmar({ abierto, alCerrar, alConfirmar, titulo, children, textoConfirmar, textoCancelar = "Cancelar", peligro, cargando }: ConfirmarProps) {
  return (
    <Modal
      abierto={abierto}
      alCerrar={alCerrar}
      titulo={titulo}
      ancho="sm"
      pie={
        <>
          <Boton variante="secundario" onClick={alCerrar} disabled={cargando}>
            {textoCancelar}
          </Boton>
          <Boton variante={peligro ? "peligro" : "principal"} onClick={alConfirmar} cargando={cargando} data-autofocus>
            {textoConfirmar}
          </Boton>
        </>
      }
    >
      {children && <div className="text-base text-texto">{children}</div>}
    </Modal>
  );
}

export function PanelLateral({ abierto, alCerrar, titulo, children }: { abierto: boolean; alCerrar: () => void; titulo: ReactNode; children: ReactNode }) {
  const ref = useFocoAtrapado(abierto, alCerrar);
  const idTitulo = useId();
  if (!abierto) return null;
  return createPortal(
    <div className="fixed inset-0 z-50 flex justify-end bg-[rgb(13_23_38/0.45)]" onMouseDown={(e) => e.target === e.currentTarget && alCerrar()}>
      <aside ref={ref} role="dialog" aria-modal="true" aria-labelledby={idTitulo} tabIndex={-1} className="dg-dialogo flex h-full w-full max-w-md flex-col border-l border-borde bg-superficie shadow-dialogo">
        <header className="flex items-center justify-between border-b border-borde-suave px-5 py-4">
          <h2 id={idTitulo} className="text-h2">
            {titulo}
          </h2>
          <BotonIcono icono={X} etiqueta="Cerrar" onClick={alCerrar} tamano="sm" />
        </header>
        <div className="flex-1 overflow-y-auto p-5">{children}</div>
      </aside>
    </div>,
    document.body,
  );
}
