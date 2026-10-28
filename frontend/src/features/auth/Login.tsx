import { zodResolver } from "@hookform/resolvers/zod";
import { Clock, Cpu, Eye, EyeOff, FileText, LockKeyhole, LogIn, Search, UserRound } from "lucide-react";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useNavigate, useSearchParams } from "react-router";
import { z } from "zod";

import { ErrorApi } from "@/api/cliente";
import { useIniciarSesion } from "@/api/hooks";
import { inicioDeRol } from "@/app/sesion";
import { Alerta, Boton, BotonIcono, Campo, Entrada, LogoDiagnostia } from "@/design-system";
import { cuentaRegresiva } from "@/lib/formato";

const esquema = z.object({
  usuario: z.string().trim().min(1, "Escribe tu usuario."),
  contrasena: z.string().min(1, "Escribe tu contraseña."),
});
type Datos = z.infer<typeof esquema>;

const MOTIVOS: Record<string, string> = {
  inactividad: "Cerramos tu sesión tras 30 minutos sin actividad.",
  expirada: "Tu sesión terminó. Ingresa de nuevo.",
};

export default function Login() {
  const [verClave, setVerClave] = useState(false);
  const [bloqueo, setBloqueo] = useState(0);
  const [parametros] = useSearchParams();
  const navegar = useNavigate();
  const ingresar = useIniciarSesion();
  const formulario = useForm<Datos>({ resolver: zodResolver(esquema), mode: "onTouched" });
  const { errors } = formulario.formState;

  useEffect(() => {
    document.title = "Iniciar sesión · DiagnostIA";
  }, []);
  useEffect(() => {
    if (bloqueo <= 0) return;
    const id = window.setInterval(() => setBloqueo((s) => Math.max(0, s - 1)), 1000);
    return () => window.clearInterval(id);
  }, [bloqueo]);

  const enviar = formulario.handleSubmit((datos) =>
    ingresar.mutate(datos, {
      onSuccess: (usuario) =>
        navegar(usuario.debe_cambiar_contrasena ? "/cambiar-contrasena" : inicioDeRol(usuario.rol), {
          replace: true,
        }),
      onError: (error) => {
        if (error instanceof ErrorApi && error.estado === 429)
          setBloqueo(Number(error.extra.segundos_restantes ?? 900));
      },
    }),
  );
  const error = ingresar.error instanceof ErrorApi ? ingresar.error : null;
  const motivo = MOTIVOS[parametros.get("motivo") ?? ""];

  return (
    <div data-rol="admin" className="grid min-h-screen bg-fondo lg:grid-cols-[1.05fr_1fr]">
      <PanelMarca />

      <main className="flex items-center justify-center px-4 py-10 sm:px-8">
        <div className="w-full max-w-xl">
          <div className="mb-8 lg:hidden">
            <LogoDiagnostia className="h-11" />
          </div>
          <div className="rounded-dialogo border border-borde bg-superficie p-6 shadow-tarjeta sm:p-10">
            <h2 className="text-h1 font-bold sm:text-titulo-tarjeta">Bienvenido de nuevo</h2>
            <p className="mt-2 text-h3 text-suave">
              Ingresa con las credenciales asignadas por el administrador.
            </p>

            <form onSubmit={enviar} noValidate className="mt-8 flex flex-col gap-5">
              <Campo etiqueta="Usuario" error={errors.usuario?.message}>
                <Entrada
                  tamano="lg"
                  placeholder="Ingresa tu usuario"
                  autoComplete="username"
                  autoCapitalize="none"
                  icono={<UserRound size={20} />}
                  {...formulario.register("usuario")}
                />
              </Campo>
              <Campo etiqueta="Contraseña" error={errors.contrasena?.message}>
                <Entrada
                  tamano="lg"
                  placeholder="Ingresa tu contraseña"
                  type={verClave ? "text" : "password"}
                  autoComplete="current-password"
                  icono={<LockKeyhole size={20} />}
                  sufijo={
                    <BotonIcono
                      icono={verClave ? EyeOff : Eye}
                      etiqueta={verClave ? "Ocultar contraseña" : "Mostrar contraseña"}
                      onClick={() => setVerClave((v) => !v)}
                    />
                  }
                  {...formulario.register("contrasena")}
                />
              </Campo>

              {motivo && !error && <Alerta tono="info">{motivo}</Alerta>}
              {bloqueo > 0 ? (
                <Alerta tono="peligro" titulo="Acceso bloqueado temporalmente">
                  Hubo 5 intentos fallidos. Podrás intentar de nuevo en{" "}
                  <span className="font-semibold tabular">{cuentaRegresiva(bloqueo)}</span>.
                </Alerta>
              ) : (
                error && <Alerta tono="peligro">{error.message}</Alerta>
              )}

              <Boton
                type="submit"
                tamano="lg"
                icono={LogIn}
                cargando={ingresar.isPending}
                disabled={bloqueo > 0}
                bloque
              >
                Ingresar
              </Boton>
            </form>

            <div className="my-6 flex items-center gap-3" aria-hidden>
              <span className="h-px flex-1 bg-borde" />
              <span className="size-2 rounded-full border border-tenue" />
              <span className="h-px flex-1 bg-borde" />
            </div>
            <Link
              to="/seguimiento"
              className="inline-flex items-center gap-2 text-h3 font-medium text-cian-texto hover:underline"
            >
              <Search size={18} aria-hidden /> Consultar una reparación como cliente
            </Link>
          </div>
        </div>
      </main>
    </div>
  );
}

const CARACTERISTICAS = [
  { icono: Cpu, texto: "Diagnóstico asistido por IA" },
  { icono: Clock, texto: "Seguimiento en tiempo real" },
  { icono: FileText, texto: "Historial de reparaciones" },
] as const;

/** Panel de marca del login (solo escritorio): logo, mensaje, caracteristicas y decoracion de circuitos. */
function PanelMarca() {
  return (
    <aside className="relative hidden overflow-hidden bg-linear-to-br from-panel-marca to-panel-marca-2 text-white lg:flex">
      <Decoracion />
      <div className="relative flex w-full flex-col p-12 xl:px-24 xl:py-16">
        <LogoDiagnostia variante="negativo" className="h-20 self-start xl:h-24" />
        <div className="my-auto max-w-xl py-12">
          <p className="eyebrow-marca text-cian">Gestión inteligente de reparaciones</p>
          <h1 className="mt-5 text-portada font-bold !text-white">
            Cada reparación,
            <br />
            bajo control.
          </h1>
          <ul className="mt-12 grid max-w-lg grid-cols-3 divide-x divide-white/20">
            {CARACTERISTICAS.map(({ icono: Icono, texto }) => (
              <li key={texto} className="px-6 first:pl-0 last:pr-0">
                <Icono size={36} strokeWidth={1.5} className="text-cian" aria-hidden />
                <p className="mt-4 text-base font-medium text-white">{texto}</p>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </aside>
  );
}

/** Circulos y trazos de circuito; puramente decorativos. */
function Decoracion() {
  return (
    <div className="pointer-events-none absolute inset-0" aria-hidden>
      <div className="absolute -top-28 -left-28 size-72 rounded-full bg-white/5" />
      <svg
        viewBox="0 0 300 220"
        className="absolute top-0 right-0 w-80 text-cian/50"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <path d="M300 18 H236 L178 76" />
        <circle cx="173" cy="81" r="6" />
        <path d="M300 58 H256 L214 100 V146 L184 176" />
        <circle cx="179" cy="181" r="6" />
        <path d="M268 0 L230 38 H196" />
        <circle cx="190" cy="38" r="4" />
      </svg>
      <svg
        viewBox="0 0 260 220"
        className="absolute bottom-0 left-0 w-64 text-cian/40"
        fill="none"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        {/* Las lineas dejan libre la franja del pie (y 115-175) */}
        <path d="M0 30 H74" />
        <circle cx="80" cy="30" r="5" />
        <path d="M0 62 H96" />
        <circle cx="102" cy="62" r="6" />
        <path d="M0 96 H46 L64 80 H130" />
        <circle cx="136" cy="80" r="4" />
        <path d="M0 184 H64 L88 206 H160" />
        <circle cx="166" cy="206" r="5" />
      </svg>
      <div className="absolute -right-32 -bottom-32 size-96 rounded-full border border-cian/40 bg-[radial-gradient(circle_at_30%_30%,var(--dg-marca-cian),transparent_65%)] opacity-50 shadow-[0_0_80px_var(--dg-marca-cian)]" />
    </div>
  );
}
