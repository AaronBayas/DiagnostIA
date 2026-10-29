import { zodResolver } from "@hookform/resolvers/zod";
import { CheckCircle2, LockKeyhole, LogIn, TimerOff } from "lucide-react";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { Link } from "react-router";
import { z } from "zod";

import { ErrorApi } from "@/api/cliente";
import { useRestablecerContrasena, useValidarRecuperacion } from "@/api/hooks";
import { Alerta, Boton, Campo, Cargando, Entrada } from "@/design-system";
import { contrasena } from "@/lib/validaciones";

import { Requisitos } from "./CambiarContrasena";
import { VolverAlLogin } from "./RecuperarContrasena";
import { TarjetaAcceso } from "./TarjetaAcceso";

const esquema = z
  .object({ nueva: contrasena, confirmacion: z.string().min(1, "Repite la contraseña.") })
  .refine((d) => d.nueva === d.confirmacion, {
    message: "Las contraseñas no coinciden.",
    path: ["confirmacion"],
  });
type Datos = z.infer<typeof esquema>;

const clasePrincipal =
  "transicion inline-flex h-12 w-full items-center justify-center gap-2 rounded-boton border border-transparent bg-acento px-5 font-medium text-sobre-acento shadow-boton hover:bg-acento-hover";

function EnlaceInvalido() {
  return (
    <TarjetaAcceso
      icono={TimerOff}
      titulo="Este enlace ya no sirve"
      descripcion="Venció o ya se usó. Los enlaces para crear una contraseña nueva sirven una sola vez y duran 30 minutos."
    >
      <div className="flex flex-col gap-4">
        <Link to="/recuperar-contrasena" className={clasePrincipal}>
          Pedir un enlace nuevo
        </Link>
        <VolverAlLogin />
      </div>
    </TarjetaAcceso>
  );
}

export default function RestablecerContrasena() {
  // El token llega en el fragmento (#) del enlace; se guarda y se quita de la barra de direcciones
  const [token] = useState(() => window.location.hash.slice(1));
  useEffect(() => {
    if (window.location.hash) window.history.replaceState(window.history.state, "", window.location.pathname);
  }, []);
  const cuenta = useValidarRecuperacion(token);
  const restablecer = useRestablecerContrasena();
  const formulario = useForm<Datos>({
    resolver: zodResolver(esquema),
    mode: "onTouched",
    defaultValues: { nueva: "", confirmacion: "" },
  });
  const { errors } = formulario.formState;
  const nueva = formulario.watch("nueva");

  if (!token) return <EnlaceInvalido />;
  if (cuenta.isLoading) return <Cargando />;
  const error = restablecer.error instanceof ErrorApi ? restablecer.error : null;
  if (cuenta.error || error?.codigo === "ENLACE_INVALIDO" || !cuenta.data) return <EnlaceInvalido />;

  if (restablecer.isSuccess) {
    return (
      <TarjetaAcceso
        icono={CheckCircle2}
        titulo="Tu contraseña cambió"
        descripcion="Por seguridad cerramos las sesiones abiertas en otros equipos. Ya puedes ingresar con tu contraseña nueva."
      >
        <Link to="/login" replace className={clasePrincipal}>
          <LogIn size={18} aria-hidden /> Ir a iniciar sesión
        </Link>
      </TarjetaAcceso>
    );
  }

  const enviar = formulario.handleSubmit((datos) => restablecer.mutate({ token, ...datos }));

  return (
    <TarjetaAcceso
      icono={LockKeyhole}
      titulo="Crea una contraseña nueva"
      descripcion={
        <>
          Hola, {cuenta.data.nombres.split(" ")[0]}. Elige una contraseña nueva para tu cuenta{" "}
          <span className="font-semibold text-titulo">{cuenta.data.usuario}</span>.
        </>
      }
    >
      <form onSubmit={enviar} noValidate className="flex flex-col gap-4">
        {/* Para que el gestor de contrasenas asocie la clave nueva a la cuenta correcta */}
        <input
          type="text"
          name="usuario"
          autoComplete="username"
          value={cuenta.data.usuario}
          readOnly
          hidden
        />
        <Campo etiqueta="Nueva contraseña" error={errors.nueva?.message}>
          <Entrada type="password" autoComplete="new-password" {...formulario.register("nueva")} />
        </Campo>
        <Requisitos valor={nueva} />
        <Campo etiqueta="Confirmar contraseña" error={errors.confirmacion?.message}>
          <Entrada type="password" autoComplete="new-password" {...formulario.register("confirmacion")} />
        </Campo>
        {restablecer.error && <Alerta tono="peligro">{restablecer.error.message}</Alerta>}
        <Boton type="submit" tamano="lg" cargando={restablecer.isPending} bloque>
          Guardar contraseña
        </Boton>
        <VolverAlLogin />
      </form>
    </TarjetaAcceso>
  );
}
