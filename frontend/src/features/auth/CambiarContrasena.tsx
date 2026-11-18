import { zodResolver } from "@hookform/resolvers/zod";
import { Check, Circle, LockKeyhole } from "lucide-react";
import { useEffect } from "react";
import { useForm } from "react-hook-form";
import { Navigate, useNavigate } from "react-router";
import { z } from "zod";

import { useCambiarContrasena, useCerrarSesion, useUsuarioActual } from "@/api/hooks";
import { inicioDeRol } from "@/app/sesion";
import { Alerta, Boton, Campo, Cargando, Entrada, cx } from "@/design-system";
import { contrasena, requisitosContrasena } from "@/lib/validaciones";

const esquema = z
  .object({ nueva: contrasena, confirmacion: z.string().min(1, "Repite la contraseña.") })
  .refine((d) => d.nueva === d.confirmacion, { message: "Las contraseñas no coinciden.", path: ["confirmacion"] });
type Datos = z.infer<typeof esquema>;

export function Requisitos({ valor }: { valor: string }) {
  return (
    <ul className="flex flex-col gap-1" aria-label="Requisitos de la contraseña">
      {requisitosContrasena(valor).map((r) => (
        <li key={r.texto} className={cx("flex items-center gap-2 text-sm", r.cumple ? "text-exito" : "text-suave")}>
          {r.cumple ? <Check size={16} aria-hidden /> : <Circle size={16} aria-hidden />}
          {r.texto}
          <span className="sr-only">{r.cumple ? "(cumplido)" : "(pendiente)"}</span>
        </li>
      ))}
    </ul>
  );
}

export default function CambiarContrasena() {
  const { data: usuario, isLoading } = useUsuarioActual();
  const cambiar = useCambiarContrasena();
  const salir = useCerrarSesion();
  const navegar = useNavigate();
  const formulario = useForm<Datos>({ resolver: zodResolver(esquema), mode: "onTouched", defaultValues: { nueva: "", confirmacion: "" } });
  const { errors } = formulario.formState;
  const nueva = formulario.watch("nueva");

  useEffect(() => {
    document.title = "Crea una nueva contraseña · DiagnostIA";
  }, []);

  if (isLoading) return <Cargando />;
  if (!usuario) return <Navigate to="/login" replace />;
  if (!usuario.debe_cambiar_contrasena) return <Navigate to={inicioDeRol(usuario.rol)} replace />;

  const enviar = formulario.handleSubmit((datos) =>
    cambiar.mutate(datos, { onSuccess: (u) => navegar(inicioDeRol(u.rol), { replace: true }) }),
  );

  return (
    <main data-rol={usuario.rol === "ADMINISTRADOR" ? "admin" : "tecnico"} className="flex min-h-screen items-center justify-center bg-fondo px-4 py-10">
      <div className="w-full max-w-md rounded-panel border border-borde bg-superficie p-6 shadow-panel sm:p-8">
        <span className="flex size-12 items-center justify-center rounded-full bg-acento-suave text-acento-texto">
          <LockKeyhole size={22} aria-hidden />
        </span>
        <h1 className="mt-4 text-h1">Crea una nueva contraseña</h1>
        <p className="mt-2 text-base text-suave">
          Hola, {usuario.nombres.split(" ")[0]}. Tu contraseña es provisional: cámbiala para que solo tú la conozcas.
        </p>
        <form onSubmit={enviar} noValidate className="mt-6 flex flex-col gap-4">
          <Campo etiqueta="Nueva contraseña" error={errors.nueva?.message}>
            <Entrada type="password" autoComplete="new-password" {...formulario.register("nueva")} />
          </Campo>
          <Requisitos valor={nueva} />
          <Campo etiqueta="Confirmar contraseña" error={errors.confirmacion?.message}>
            <Entrada type="password" autoComplete="new-password" {...formulario.register("confirmacion")} />
          </Campo>
          {cambiar.error && <Alerta tono="peligro">{cambiar.error.message}</Alerta>}
          <Boton type="submit" tamano="lg" cargando={cambiar.isPending} bloque>
            Guardar y continuar
          </Boton>
          <button
            type="button"
            className="inline-flex min-h-11 items-center self-center px-2 text-sm font-medium text-acento-texto hover:underline"
            onClick={() => salir.mutate(undefined, { onSettled: () => navegar("/login", { replace: true }) })}
          >
            Cerrar sesión
          </button>
        </form>
      </div>
    </main>
  );
}
