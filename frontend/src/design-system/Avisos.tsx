import { CheckCircle2, Info, X, XCircle } from "lucide-react";
import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";

import { cx } from "./cx";

type Tono = "exito" | "peligro" | "info";
type Aviso = { id: number; tono: Tono; texto: string };
type Contexto = { mostrar: (texto: string, tono?: Tono) => void };

const ContextoAvisos = createContext<Contexto>({ mostrar: () => undefined });
let siguienteId = 1;

/** Toasts abajo a la derecha (abajo al centro en movil), anunciados por lectores de pantalla. */
export function ProveedorAvisos({ children }: { children: ReactNode }) {
  const [avisos, setAvisos] = useState<Aviso[]>([]);
  const quitar = useCallback((id: number) => setAvisos((a) => a.filter((x) => x.id !== id)), []);
  const mostrar = useCallback(
    (texto: string, tono: Tono = "exito") => {
      const id = siguienteId++;
      setAvisos((a) => [...a.slice(-2), { id, tono, texto }]);
      window.setTimeout(() => quitar(id), 5000);
    },
    [quitar],
  );
  const valor = useMemo(() => ({ mostrar }), [mostrar]);
  return (
    <ContextoAvisos.Provider value={valor}>
      {children}
      <div aria-live="polite" className="pointer-events-none fixed inset-x-0 bottom-4 z-[60] flex flex-col items-center gap-2 px-4 sm:inset-x-auto sm:right-4 sm:items-end">
        {avisos.map((aviso) => {
          const Icono = aviso.tono === "exito" ? CheckCircle2 : aviso.tono === "peligro" ? XCircle : Info;
          return (
            <div
              key={aviso.id}
              role={aviso.tono === "peligro" ? "alert" : "status"}
              className="dg-dialogo pointer-events-auto flex w-full max-w-sm items-start gap-3 rounded-boton border border-borde bg-superficie px-4 py-3 shadow-dialogo"
            >
              <Icono size={20} className={cx("mt-px shrink-0", aviso.tono === "exito" ? "text-exito" : aviso.tono === "peligro" ? "text-peligro" : "text-info")} aria-hidden />
              <p className="flex-1 text-base text-titulo">{aviso.texto}</p>
              <button type="button" aria-label="Cerrar aviso" onClick={() => quitar(aviso.id)} className="text-suave hover:text-titulo">
                <X size={16} aria-hidden />
              </button>
            </div>
          );
        })}
      </div>
    </ContextoAvisos.Provider>
  );
}

export function useAvisos(): Contexto {
  return useContext(ContextoAvisos);
}
