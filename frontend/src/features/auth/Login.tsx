import { zodResolver } from "@hookform/resolvers/zod";
import { Eye, EyeOff, LockKeyhole, LogIn, Search, UserRound } from "lucide-react";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useNavigate, useSearchParams } from "react-router";
import { z } from "zod";

import { ErrorApi } from "@/api/cliente";
import { useIniciarSesion } from "@/api/hooks";
import { inicioDeRol } from "@/app/sesion";
import { Alerta, Boton, BotonIcono, Campo, Entrada, LogoDiagnostia, LogoServitec } from "@/design-system";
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
      onSuccess: (usuario) => navegar(usuario.debe_cambiar_contrasena ? "/cambiar-contrasena" : inicioDeRol(usuario.rol), { replace: true }),
      onError: (error) => {
        if (error instanceof ErrorApi && error.estado === 429) setBloqueo(Number(error.extra.segundos_restantes ?? 900));
      },
    }),
  );
  const error = ingresar.error instanceof ErrorApi ? ingresar.error : null;
  const motivo = MOTIVOS[parametros.get("motivo") ?? ""];

  return (
    <div data-rol="admin" className="grid min-h-screen bg-fondo lg:grid-cols-[1.05fr_1fr]">
      <aside className="hidden flex-col justify-between bg-barra p-12 text-white lg:flex">
        <LogoServitec claro className="h-10" />
        <div className="max-w-md">
          <p className="eyebrow text-white/85">Gestión de reparaciones</p>
          <h1 className="mt-3 text-display font-semibold !text-white">Cada reparación, bajo control.</h1>
          <p className="mt-4 text-h3 text-white/90">
            Registra ingresos, apóyate en el diagnóstico asistido por IA y mantén informado a cada cliente desde que entrega su equipo hasta que lo retira.
          </p>
        </div>
        <p className="text-sm text-white/85">Centro Servicio Norte</p>
      </aside>

      <main className="flex items-center justify-center px-4 py-10 sm:px-8">
        <div className="w-full max-w-sm">
          <div className="mb-8 text-titulo lg:hidden">
            <LogoServitec className="h-9 text-acento" />
          </div>
          <h2 className="text-h1">Iniciar sesión</h2>
          <p className="mt-1 text-base text-suave">Ingresa con el usuario que te asignó el administrador.</p>

          <form onSubmit={enviar} noValidate className="mt-8 flex flex-col gap-4">
            <Campo etiqueta="Usuario" error={errors.usuario?.message}>
              <Entrada autoComplete="username" autoCapitalize="none" icono={<UserRound size={16} />} {...formulario.register("usuario")} />
            </Campo>
            <Campo etiqueta="Contraseña" error={errors.contrasena?.message}>
              <Entrada
                type={verClave ? "text" : "password"}
                autoComplete="current-password"
                icono={<LockKeyhole size={16} />}
                sufijo={
                  <BotonIcono
                    icono={verClave ? EyeOff : Eye}
                    etiqueta={verClave ? "Ocultar contraseña" : "Mostrar contraseña"}
                    tamano="sm"
                    onClick={() => setVerClave((v) => !v)}
                  />
                }
                {...formulario.register("contrasena")}
              />
            </Campo>

            {motivo && !error && <Alerta tono="info">{motivo}</Alerta>}
            {bloqueo > 0 ? (
              <Alerta tono="peligro" titulo="Acceso bloqueado temporalmente">
                Hubo 5 intentos fallidos. Podrás intentar de nuevo en <span className="font-semibold tabular">{cuentaRegresiva(bloqueo)}</span>.
              </Alerta>
            ) : (
              error && <Alerta tono="peligro">{error.message}</Alerta>
            )}

            <Boton type="submit" tamano="lg" icono={LogIn} cargando={ingresar.isPending} disabled={bloqueo > 0} bloque>
              Ingresar
            </Boton>
          </form>

          <div className="mt-8 border-t border-borde pt-6">
            <Link to="/seguimiento" className="inline-flex items-center gap-2 font-medium text-acento-texto hover:underline">
              <Search size={16} aria-hidden /> Consultar una reparación como cliente
            </Link>
          </div>
          {import.meta.env.DEV && <p className="mt-6 text-xs text-tenue">Modo desarrollo: las credenciales de demostración están en el README.</p>}
          <p className="mt-10 text-xs text-tenue">
            <LogoDiagnostia />
          </p>
        </div>
      </main>
    </div>
  );
}
