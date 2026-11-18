import { Bell, CheckCheck, LogOut, Menu, Moon, Sun, X, type LucideIcon } from "lucide-react";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router";

import { useBandeja, useCerrarSesion, useContadorActivos, useMarcarLeida, useUsuarioActual } from "@/api/hooks";
import { Avatar, BotonIcono, LogoDiagnostia, cx } from "@/design-system";
import { hace } from "@/lib/formato";

import { useTema } from "./proveedores";

export type ItemMenu = { a: string; texto: string; icono: LucideIcon; contador?: boolean; exacto?: boolean };

type Props = { rol: "admin" | "tecnico"; subtitulo: string; menu: ItemMenu[]; titulo: (ruta: string) => string };

export function AppShell({ rol, subtitulo, menu, titulo }: Props) {
  const [menuAbierto, setMenuAbierto] = useState(false);
  const ubicacion = useLocation();
  const { data: usuario } = useUsuarioActual();
  const contador = useContadorActivos(Boolean(usuario));
  useEffect(() => setMenuAbierto(false), [ubicacion.pathname]);
  useEffect(() => {
    document.title = `${titulo(ubicacion.pathname)} · DiagnostIA`;
  }, [titulo, ubicacion.pathname]);

  return (
    <div data-rol={rol} className="min-h-screen bg-fondo">
      <a href="#contenido" className="sr-only focus:not-sr-only focus:fixed focus:top-2 focus:left-2 focus:z-[70] focus:rounded-boton focus:bg-superficie focus:px-3 focus:py-2">
        Saltar al contenido
      </a>
      {menuAbierto && <div className="fixed inset-0 z-30 bg-[rgb(13_23_38/0.45)] lg:hidden" onClick={() => setMenuAbierto(false)} aria-hidden />}
      <aside
        className={cx(
          "fixed inset-y-0 left-0 z-40 flex w-64 flex-col bg-barra text-white transition-transform lg:translate-x-0",
          menuAbierto ? "translate-x-0" : "-translate-x-full",
        )}
        aria-label="Navegación principal"
      >
        <div className="flex items-center justify-between px-5 pt-5 pb-4">
          <LogoDiagnostia variante="negativo" className="h-10" />
          <BotonIcono icono={X} etiqueta="Cerrar menú" tono="barra" className="lg:hidden" onClick={() => setMenuAbierto(false)} />
        </div>
        <div className="mx-4 mb-4 rounded-boton bg-white/8 px-3 py-2.5">
          <p className="text-xs text-white/90">Centro Servicio Norte</p>
          <p className="text-sm font-semibold">{rol === "admin" ? "Administración" : "Área técnica"}</p>
        </div>
        <nav className="flex-1 overflow-y-auto px-3">
          <ul className="flex flex-col gap-0.5">
            {menu.map((item) => (
              <li key={item.a}>
                <NavLink
                  to={item.a}
                  end={item.exacto}
                  className={({ isActive }) =>
                    cx(
                      "transicion relative flex h-10 items-center gap-3 rounded-boton px-3 text-base",
                      isActive ? "bg-white/12 font-semibold text-white" : "text-white/90 hover:bg-white/8 hover:text-white",
                    )
                  }
                >
                  {({ isActive }) => (
                    <>
                      {isActive && <span className="absolute top-2 bottom-2 left-0 w-1 rounded-r bg-barra-activo" aria-hidden />}
                      <item.icono size={20} aria-hidden />
                      <span className="flex-1">{item.texto}</span>
                      {item.contador && contador.data ? (
                        <span className="rounded-full bg-white/15 px-2 text-xs font-semibold tabular" aria-label={`${contador.data.tickets_activos} activos`}>
                          {contador.data.tickets_activos}
                        </span>
                      ) : null}
                    </>
                  )}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
        {usuario && (
          <div className="flex items-center gap-3 border-t border-white/10 px-5 py-4">
            <Avatar nombre={usuario.nombre_completo} foto={usuario.foto_url} tamano={36} />
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold">{usuario.nombre_completo}</p>
              <p className="truncate text-xs text-white/90">{usuario.usuario}</p>
            </div>
          </div>
        )}
      </aside>

      <div className="lg:pl-64">
        <header className="sticky top-0 z-20 flex h-16 items-center gap-3 border-b border-borde bg-superficie/95 px-4 backdrop-blur sm:px-6">
          <BotonIcono icono={Menu} etiqueta="Abrir menú" className="lg:hidden" onClick={() => setMenuAbierto(true)} />
          <div className="min-w-0 flex-1">
            <p className="truncate text-h3 font-semibold text-titulo">{titulo(ubicacion.pathname)}</p>
            <p className="truncate text-xs text-suave">{subtitulo}</p>
          </div>
          <Campana />
          <BotonTema />
          <BotonSalir />
        </header>
        <main id="contenido" className="mx-auto w-full max-w-[1400px] px-4 py-6 sm:px-6 lg:py-8">
          <Outlet />
        </main>
        <footer className="px-6 pb-6 text-center text-xs text-tenue">
          DiagnostIA · Ingeniería de Software, UNEMI
        </footer>
      </div>
    </div>
  );
}

function BotonTema() {
  const { tema, alternar } = useTema();
  return <BotonIcono icono={tema === "oscuro" ? Sun : Moon} etiqueta="Cambiar tema" onClick={alternar} />;
}

function BotonSalir() {
  const salir = useCerrarSesion();
  const navegar = useNavigate();
  return (
    <BotonIcono
      icono={LogOut}
      etiqueta="Cerrar sesión"
      onClick={() => salir.mutate(undefined, { onSettled: () => navegar("/login", { replace: true }) })}
    />
  );
}

function Campana() {
  const [abierto, setAbierto] = useState(false);
  const { data: usuario } = useUsuarioActual();
  const bandeja = useBandeja(Boolean(usuario));
  const marcar = useMarcarLeida();
  const navegar = useNavigate();
  const ref = useRef<HTMLDivElement>(null);
  const sinLeer = bandeja.data?.sin_leer ?? 0;
  const base = usuario?.rol === "ADMINISTRADOR" ? "/admin/tickets" : "/tecnico/tickets";

  useEffect(() => {
    if (!abierto) return;
    const fuera = (e: MouseEvent) => !ref.current?.contains(e.target as Node) && setAbierto(false);
    const escape = (e: KeyboardEvent) => e.key === "Escape" && setAbierto(false);
    document.addEventListener("mousedown", fuera);
    document.addEventListener("keydown", escape);
    return () => {
      document.removeEventListener("mousedown", fuera);
      document.removeEventListener("keydown", escape);
    };
  }, [abierto]);

  return (
    <div ref={ref} className="relative">
      <button
        type="button"
        aria-label={sinLeer ? `Notificaciones, ${sinLeer > 99 ? "99+" : sinLeer} sin leer` : "Notificaciones"}
        aria-expanded={abierto}
        onClick={() => setAbierto((a) => !a)}
        className="transicion relative inline-flex size-10 items-center justify-center rounded-boton text-suave hover:bg-superficie-2 hover:text-titulo"
      >
        <Bell size={20} aria-hidden />
        {sinLeer > 0 && (
          <span className="absolute top-1.5 right-1.5 min-w-4 rounded-full bg-peligro px-1 text-center text-[11px] leading-4 font-semibold text-white tabular">
            {sinLeer > 99 ? "99+" : sinLeer}
          </span>
        )}
      </button>
      {abierto && (
        // Celular: fijo bajo la barra superior con 1rem a cada lado (centrado y siempre dentro de la pantalla;
        // anclado a la campana se salia por la izquierda). Desde sm: desplegable bajo la campana.
        <div
          role="dialog"
          aria-label="Notificaciones"
          className="dg-dialogo fixed inset-x-4 top-[4.5rem] z-40 rounded-panel border border-borde bg-superficie shadow-dialogo sm:absolute sm:inset-x-auto sm:top-auto sm:right-0 sm:mt-2 sm:w-[22rem]"
        >
          <div className="flex items-center justify-between border-b border-borde-suave px-4 py-3">
            <p className="text-h3 font-semibold">Notificaciones</p>
            <button type="button" className="inline-flex items-center gap-1 text-sm font-medium text-acento-texto disabled:opacity-50" disabled={!sinLeer} onClick={() => marcar.mutate("todas")}>
              <CheckCheck size={16} aria-hidden /> Marcar todo como leído
            </button>
          </div>
          <ul className="max-h-[min(24rem,calc(100dvh-10rem))] overflow-y-auto overscroll-contain">
            {bandeja.data?.elementos.length === 0 && <li className="px-4 py-6 text-center text-sm text-suave">No tienes avisos</li>}
            {bandeja.data?.elementos.map((n) => (
              <li key={n.id}>
                <button
                  type="button"
                  onClick={() => {
                    if (!n.leida) marcar.mutate(n.id);
                    setAbierto(false);
                    navegar(`${base}/${n.codigo}`);
                  }}
                  className={cx("transicion flex w-full gap-3 border-b border-borde-suave px-4 py-3 text-left hover:bg-superficie-2", !n.leida && "bg-acento-suave/50")}
                >
                  <span className={cx("mt-1.5 size-2 shrink-0 rounded-full", n.leida ? "bg-transparent" : "bg-acento")} aria-hidden />
                  <span className="min-w-0">
                    <span className="block text-base text-titulo">{n.mensaje}</span>
                    <span className="text-xs text-suave">{hace(n.fecha)}</span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}

export function Migas({ children }: { children: ReactNode }) {
  return <span className="inline-flex flex-wrap items-center gap-1">{children}</span>;
}
