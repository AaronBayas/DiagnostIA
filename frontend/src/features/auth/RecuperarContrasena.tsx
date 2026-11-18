import { zodResolver } from "@hookform/resolvers/zod";
import { ArrowLeft, KeyRound, MailCheck, Send, UserRound } from "lucide-react";
import { useForm } from "react-hook-form";
import { Link } from "react-router";
import { z } from "zod";

import { useSolicitarRecuperacion } from "@/api/hooks";
import { Alerta, Boton, Campo, Entrada } from "@/design-system";

import { TarjetaAcceso } from "./TarjetaAcceso";

const esquema = z.object({ identificador: z.string().trim().min(1, "Escribe tu usuario o tu correo.") });
type Datos = z.infer<typeof esquema>;

export function VolverAlLogin() {
  return (
    <Link
      to="/login"
      className="inline-flex min-h-11 items-center gap-2 self-center px-2 text-sm font-medium text-acento-texto hover:underline"
    >
      <ArrowLeft size={16} aria-hidden /> Volver a iniciar sesión
    </Link>
  );
}

export default function RecuperarContrasena() {
  const solicitar = useSolicitarRecuperacion();
  const formulario = useForm<Datos>({
    resolver: zodResolver(esquema),
    mode: "onTouched",
    defaultValues: { identificador: "" },
  });
  const { errors } = formulario.formState;

  if (solicitar.isSuccess) {
    return (
      <TarjetaAcceso
        icono={MailCheck}
        titulo="Revisa tu correo"
        descripcion="Si los datos corresponden a una cuenta activa, te enviamos un enlace para crear una contraseña nueva. Revisa también la carpeta de spam."
      >
        <div className="flex flex-col gap-4">
          <Alerta tono="info">El enlace sirve una sola vez y vence en 30 minutos.</Alerta>
          <Boton variante="secundario" tamano="lg" bloque onClick={() => solicitar.reset()}>
            No me llegó: intentar de nuevo
          </Boton>
          <VolverAlLogin />
        </div>
      </TarjetaAcceso>
    );
  }

  const enviar = formulario.handleSubmit(({ identificador }) => solicitar.mutate(identificador));

  return (
    <TarjetaAcceso
      icono={KeyRound}
      titulo="¿Olvidaste tu contraseña?"
      descripcion="Escribe tu usuario o el correo de tu cuenta y te enviaremos un enlace para crear una contraseña nueva."
    >
      <form onSubmit={enviar} noValidate className="flex flex-col gap-4">
        <Campo etiqueta="Usuario o correo" error={errors.identificador?.message}>
          <Entrada
            autoComplete="username"
            autoCapitalize="none"
            icono={<UserRound size={18} />}
            {...formulario.register("identificador")}
          />
        </Campo>
        {solicitar.error && <Alerta tono="peligro">{solicitar.error.message}</Alerta>}
        <Boton type="submit" tamano="lg" icono={Send} cargando={solicitar.isPending} bloque>
          Enviar enlace
        </Boton>
        <VolverAlLogin />
      </form>
    </TarjetaAcceso>
  );
}
