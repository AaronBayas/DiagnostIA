import { useQueryClient } from "@tanstack/react-query";
import { ShieldAlert } from "lucide-react";
import { useEffect, type ReactNode } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router";

import { alExpirarSesion, api } from "@/api/cliente";
import { useUsuarioActual } from "@/api/hooks";
import type { Rol } from "@/api/tipos";
import { Cargando, EstadoVacio } from "@/design-system";

const MINUTOS_INACTIVIDAD = 30;

export function inicioDeRol(rol: Rol): string {
  return rol === "ADMINISTRADOR" ? "/admin" : "/tecnico";
}

/** Cierra la sesion tras 30 minutos sin actividad (RF-03). */
function useCierrePorInactividad(activo: boolean) {
  const navegar = useNavigate();
  const cliente = useQueryClient();
  useEffect(() => {
    if (!activo) return;
    let temporizador = 0;
    const cerrar = async () => {
      await api.post("/auth/logout").catch(() => undefined);
      cliente.clear();
      navegar("/login?motivo=inactividad", { replace: true });
    };
    const reiniciar = () => {
      window.clearTimeout(temporizador);
      temporizador = window.setTimeout(cerrar, MINUTOS_INACTIVIDAD * 60_000);
    };
    const eventos = ["pointerdown", "keydown", "scroll", "visibilitychange"] as const;
    eventos.forEach((e) => window.addEventListener(e, reiniciar, { passive: true }));
    reiniciar();
    return () => {
      window.clearTimeout(temporizador);
      eventos.forEach((e) => window.removeEventListener(e, reiniciar));
    };
  }, [activo, cliente, navegar]);
}

export function RutaProtegida({ rol, children }: { rol: Rol; children: ReactNode }) {
  const { data: usuario, isLoading, error } = useUsuarioActual();
  const ubicacion = useLocation();
  const navegar = useNavigate();
  const cliente = useQueryClient();
  useCierrePorInactividad(Boolean(usuario));
  useEffect(() => {
    alExpirarSesion(() => {
      cliente.clear();
      navegar("/login?motivo=expirada", { replace: true });
    });
  }, [cliente, navegar]);

  if (isLoading) return <Cargando texto="Verificando tu sesión…" />;
  if (error || !usuario) return <Navigate to="/login" replace state={{ desde: ubicacion.pathname }} />;
  if (usuario.debe_cambiar_contrasena) return <Navigate to="/cambiar-contrasena" replace />;
  if (usuario.rol !== rol) return <SinAcceso destino={inicioDeRol(usuario.rol)} />;
  return <>{children}</>;
}

export function SinAcceso({ destino }: { destino: string }) {
  return (
    <main className="flex min-h-screen items-center justify-center bg-fondo p-4">
      <EstadoVacio
        icono={ShieldAlert}
        titulo="No tienes acceso a esta sección"
        descripcion="Esta página es de otro rol. Vuelve a tu inicio para continuar."
        accion={
          <Link to={destino} className="font-medium text-acento-texto underline-offset-4 hover:underline">
            Ir a mi inicio
          </Link>
        }
      />
    </main>
  );
}

/** La raiz redirige segun la sesion. */
export function RedireccionInicio() {
  const { data: usuario, isLoading } = useUsuarioActual();
  if (isLoading) return <Cargando />;
  if (!usuario) return <Navigate to="/login" replace />;
  if (usuario.debe_cambiar_contrasena) return <Navigate to="/cambiar-contrasena" replace />;
  return <Navigate to={inicioDeRol(usuario.rol)} replace />;
}
