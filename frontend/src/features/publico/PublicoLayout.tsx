import { MessageCircle, Moon, Search, Sun } from "lucide-react";
import { useEffect, type ReactNode } from "react";
import { Link, useNavigate } from "react-router";

import { useConfiguracionPublica, useSalirPortal } from "@/api/hooks";
import { useTema } from "@/app/proveedores";
import { BotonIcono, LogoDiagnostia, LogoServitec } from "@/design-system";

export function enlaceWhatsApp(numero: string, codigo?: string): string {
  const texto = codigo ? `Hola, consulto por mi reparación ${codigo}` : "Hola, tengo una consulta sobre mi reparación";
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

export function PublicoLayout({ titulo, children, conSalida }: { titulo: string; children: ReactNode; conSalida?: boolean }) {
  const cfg = useConfiguracionPublica();
  const { tema, alternar } = useTema();
  useEffect(() => {
    document.title = `${titulo} · ${cfg.data?.negocio ?? "Servitec"}`;
  }, [titulo, cfg.data?.negocio]);
  return (
    <div data-rol="cliente" className="flex min-h-screen flex-col bg-fondo">
      <header className="border-b border-borde bg-superficie">
        <div className="mx-auto flex h-16 max-w-5xl items-center justify-between gap-3 px-4">
          <Link to="/seguimiento" className="flex items-center gap-3 text-titulo">
            <LogoServitec className="h-8 text-[var(--dg-titulo)]" />
            <span className="hidden border-l border-borde pl-3 text-sm text-suave sm:inline">Seguimiento de reparación</span>
          </Link>
          <div className="flex items-center gap-1">
            {conSalida && <span className="hidden sm:block"><BotonOtroCodigo /></span>}
            <BotonIcono icono={tema === "oscuro" ? Sun : Moon} etiqueta="Cambiar tema" onClick={alternar} />
          </div>
        </div>
      </header>
      <main id="contenido" className="mx-auto w-full max-w-5xl flex-1 px-4 py-6 sm:py-10">
        {children}
      </main>
      <footer className="border-t border-borde bg-superficie">
        <div className="mx-auto flex max-w-5xl flex-col gap-3 px-4 py-6 text-sm text-suave sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="font-medium text-titulo">{cfg.data?.negocio ?? "Servitec"}</p>
            <p>
              {cfg.data?.direccion} · Teléfono {cfg.data?.telefono}
            </p>
          </div>
          <div className="flex flex-wrap gap-x-4 gap-y-2">
            <Link to="/terminos" className="hover:text-titulo hover:underline">
              Términos y condiciones
            </Link>
            <Link to="/login" className="hover:text-titulo hover:underline">
              Acceso del personal
            </Link>
          </div>
        </div>
        <p className="mx-auto max-w-5xl px-4 pb-6 text-xs text-tenue">
          <LogoDiagnostia /> · Ingeniería de software: Aaron Bayas Caicedo y Jostin Chalan Mora, UNEMI
        </p>
      </footer>
    </div>
  );
}
