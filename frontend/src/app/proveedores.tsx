import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";

import { ErrorApi } from "@/api/cliente";
import { ProveedorAvisos } from "@/design-system";

export function crearClienteConsultas(): QueryClient {
  return new QueryClient({
    defaultOptions: {
      queries: {
        refetchOnWindowFocus: true,
        staleTime: 10_000,
        retry: (intentos, error) => {
          if (error instanceof ErrorApi && error.estado >= 400 && error.estado < 500) return false;
          return intentos < 2;
        },
      },
    },
  });
}

type Tema = "claro" | "oscuro";
const ContextoTema = createContext<{ tema: Tema; alternar: () => void }>({ tema: "claro", alternar: () => undefined });

function temaInicial(): Tema {
  return document.documentElement.dataset.tema === "oscuro" ? "oscuro" : "claro";
}

/** Tema claro u oscuro; la preferencia se recuerda en localStorage (RF-35). */
export function ProveedorTema({ children }: { children: ReactNode }) {
  const [tema, setTema] = useState<Tema>(temaInicial);
  useEffect(() => {
    if (tema === "oscuro") document.documentElement.dataset.tema = "oscuro";
    else delete document.documentElement.dataset.tema;
    try {
      localStorage.setItem("dg-tema", tema);
    } catch {
      /* almacenamiento no disponible */
    }
  }, [tema]);
  const alternar = useCallback(() => setTema((t) => (t === "oscuro" ? "claro" : "oscuro")), []);
  const valor = useMemo(() => ({ tema, alternar }), [tema, alternar]);
  return <ContextoTema.Provider value={valor}>{children}</ContextoTema.Provider>;
}

export function useTema() {
  return useContext(ContextoTema);
}

export function Proveedores({ children, cliente }: { children: ReactNode; cliente: QueryClient }) {
  return (
    <QueryClientProvider client={cliente}>
      <ProveedorTema>
        <ProveedorAvisos>{children}</ProveedorAvisos>
      </ProveedorTema>
    </QueryClientProvider>
  );
}
