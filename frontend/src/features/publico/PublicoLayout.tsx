import { MessageCircle, Moon, Search, Sun } from "lucide-react";
import { useEffect, type ReactNode } from "react";
import { Link, useNavigate } from "react-router";

import { useConfiguracionPublica, useSalirPortal } from "@/api/hooks";
import { useTema } from "@/app/proveedores";
import { BotonIcono, LogoDiagnostia, cx } from "@/design-system";

export function enlaceWhatsApp(numero: string, codigo?: string): string {
  const texto = codigo
    ? `Hola, consulto por mi reparación ${codigo}`
    : "Hola, tengo una consulta sobre mi reparación";
  return `https://wa.me/${numero}?text=${encodeURIComponent(texto)}`;
}

export function BotonWhatsApp({ codigo, bloque }: { codigo?: string; bloque?: boolean }) {
  const cfg = useConfiguracionPublica();
  if (!cfg.data) return null;
  return (
    <a
      href={enlaceWhatsApp(cfg.data.whatsapp, codigo)}
      target="_blank"
      rel="noopener noreferrer"
      className={`transicion inline-flex h-12 items-center justify-center gap-2 rounded-boton border border-borde bg-superficie px-5 font-medium text-titulo hover:bg-superficie-2 ${bloque ? "w-full" : ""}`}
    >
      <MessageCircle size={18} aria-hidden /> Contactar por WhatsApp
    </a>
  );
}

export function BotonOtroCodigo({ bloque }: { bloque?: boolean }) {
  const salir = useSalirPortal();
  const navegar = useNavigate();
  return (
    <button
      type="button"
      onClick={() => salir.mutate(undefined, { onSettled: () => navegar("/seguimiento", { replace: true }) })}
      className={`transicion inline-flex h-12 items-center justify-center gap-2 rounded-boton px-5 font-medium text-acento-texto hover:bg-acento-suave ${bloque ? "w-full" : ""}`}
    >
      <Search size={18} aria-hidden /> Consultar otro código
    </button>
  );
}

type PropsLayout = {
  titulo: string;
  children: ReactNode;
  conSalida?: boolean;
  /** Franja de portada a todo el ancho, entre el encabezado y el contenido. */
  portada?: ReactNode;
  /** Contenedor ancho (pantalla de consulta) en lugar del estandar de lectura. */
  amplio?: boolean;
};

export function PublicoLayout({ titulo, children, conSalida, portada, amplio }: PropsLayout) {
  const cfg = useConfiguracionPublica();
  const { tema, alternar } = useTema();
  useEffect(() => {
    document.title = `${titulo} · ${cfg.data?.negocio ?? "DiagnostIA"}`;
  }, [titulo, cfg.data?.negocio]);
  const ancho = amplio ? "max-w-portal" : "max-w-5xl";
  return (
    <div data-rol="cliente" className="flex min-h-screen flex-col bg-fondo">
      <header className="border-b border-borde bg-superficie">
        <div className={cx("mx-auto flex h-16 items-center justify-between gap-3 px-4 sm:px-8", ancho)}>
          <Link to="/seguimiento" className="flex items-center gap-4 text-titulo">
            <LogoDiagnostia className="h-10" />
            <span className="hidden border-l border-borde pl-4 text-base text-suave sm:inline">
              Seguimiento de reparación
            </span>
          </Link>
          <div className="flex items-center gap-1">
            {conSalida && (
              <span className="hidden sm:block">
                <BotonOtroCodigo />
              </span>
            )}
            <BotonIcono icono={tema === "oscuro" ? Sun : Moon} etiqueta="Cambiar tema" onClick={alternar} />
          </div>
        </div>
      </header>
      {portada}
      <main id="contenido" className={cx("mx-auto w-full flex-1 px-4 py-6 sm:px-8 sm:py-10", ancho)}>
        {children}
      </main>
      <footer className="border-t border-borde bg-superficie">
        <div
          className={cx(
            "mx-auto flex flex-col gap-3 px-4 py-6 text-sm text-suave sm:px-8 md:flex-row md:items-center md:justify-between",
            ancho,
          )}
        >
          <div className="flex flex-col gap-1 sm:flex-row sm:items-center sm:gap-4">
            <p className="text-h3 font-bold text-titulo">
              Diagnost<span className="text-cian-texto">IA</span>
            </p>
            <p className="sm:border-l sm:border-borde sm:pl-4">
              Ingenieros de software: Aaron Bayas Caicedo y Jostin Chalan Mora, UNEMI
            </p>
          </div>
          <nav aria-label="Enlaces del portal" className="flex flex-wrap gap-x-6 gap-y-2">
            <Link to="/terminos" className="inline-flex min-h-8 items-center hover:text-titulo hover:underline">
              Términos y condiciones
            </Link>
            <Link to="/login" className="inline-flex min-h-8 items-center hover:text-titulo hover:underline">
              Acceso del personal
            </Link>
          </nav>
        </div>
      </footer>
    </div>
  );
}
