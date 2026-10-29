import type { LucideIcon } from "lucide-react";
import { useEffect, type ReactNode } from "react";

import { LogoDiagnostia } from "@/design-system";

/** Tarjeta centrada de las pantallas de acceso sin sesion (recuperar y restablecer la contrasena). */
export function TarjetaAcceso({
  icono: Icono,
  titulo,
  descripcion,
  children,
}: {
  icono: LucideIcon;
  titulo: string;
  descripcion?: ReactNode;
  children: ReactNode;
}) {
  useEffect(() => {
    document.title = `${titulo} · DiagnostIA`;
  }, [titulo]);
  return (
    <main
      data-rol="admin"
      className="flex min-h-screen flex-col items-center justify-center gap-8 bg-fondo px-4 py-10"
    >
      <LogoDiagnostia className="h-11" />
      <div className="w-full max-w-md rounded-panel border border-borde bg-superficie p-6 shadow-panel sm:p-8">
        <span className="flex size-12 items-center justify-center rounded-full bg-acento-suave text-acento-texto">
          <Icono size={22} aria-hidden />
        </span>
        <h1 className="mt-4 text-h1">{titulo}</h1>
        {descripcion && <p className="mt-2 text-base text-suave">{descripcion}</p>}
        <div className="mt-6">{children}</div>
      </div>
    </main>
  );
}
