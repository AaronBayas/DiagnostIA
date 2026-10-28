import { zodResolver } from "@hookform/resolvers/zod";
import { MessageSquareText, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { useNavigate, useSearchParams } from "react-router";
import { z } from "zod";

import { ErrorApi } from "@/api/cliente";
import { useConfiguracionPublica, useConsultar } from "@/api/hooks";
import { Alerta, Boton, Campo, Entrada, Panel } from "@/design-system";
import { cuentaRegresiva } from "@/lib/formato";

import { PublicoLayout } from "./PublicoLayout";

const esquema = z.object({
  codigo: z.string().trim().regex(/^[A-Z0-9]{4,8}$/, "El código tiene de 4 a 8 letras y números."),
  ultimos4: z.string().regex(/^\d{4}$/, "Escribe los 4 últimos dígitos."),
});
type Datos = z.infer<typeof esquema>;

const PASOS = ["Ingresa tu código", "Revisa el progreso", "Responde si hay una orden"];

export default function Seguimiento() {
  const [parametros] = useSearchParams();
  const navegar = useNavigate();
  const consultar = useConsultar();
  const cfg = useConfiguracionPublica();
  const [bloqueo, setBloqueo] = useState(0);
  const formulario = useForm<Datos>({
    resolver: zodResolver(esquema),
    mode: "onTouched",
    defaultValues: { codigo: (parametros.get("codigo") ?? "").toUpperCase().slice(0, 8), ultimos4: "" },
  });
  const { errors } = formulario.formState;
  useEffect(() => {
    if (bloqueo <= 0) return;
    const id = window.setInterval(() => setBloqueo((s) => Math.max(0, s - 1)), 1000);
    return () => window.clearInterval(id);
  }, [bloqueo]);

  const enviar = formulario.handleSubmit((d) =>
    consultar.mutate(d, {
      onSuccess: () => navegar("/seguimiento/estado"),
      onError: (e) => e instanceof ErrorApi && e.estado === 429 && setBloqueo(Number(e.extra.segundos_restantes ?? 900)),
    }),
  );
  const error = consultar.error instanceof ErrorApi ? consultar.error : null;

  return (
    <PublicoLayout titulo="Consulta tu reparación">
      <div className="grid gap-6 lg:grid-cols-[1.1fr_1fr] lg:gap-10">
        <section>
          <p className="eyebrow text-acento-texto">Seguimiento en línea</p>
          <h1 className="mt-2 text-[2rem] leading-tight font-semibold tracking-[-0.02em] text-titulo sm:text-display">Consulta el estado de tu reparación</h1>
          <p className="mt-3 text-h3 text-suave">Mira en qué etapa está tu equipo, sin llamar ni ir al local.</p>
          <ol className="mt-6 grid gap-3 sm:grid-cols-3">
            {PASOS.map((p, i) => (
              <li key={p} className="flex items-center gap-3 rounded-boton border border-borde bg-superficie p-3">
                <span className="flex size-8 shrink-0 items-center justify-center rounded-full bg-acento-suave font-semibold text-acento-texto">{i + 1}</span>
                <span className="text-base text-titulo">{p}</span>
              </li>
            ))}
          </ol>
        </section>

        <Panel>
          <form onSubmit={enviar} noValidate className="flex flex-col gap-4">
            <Campo etiqueta="Código de seguimiento" error={errors.codigo?.message}>
              <Entrada
                className="codigo h-12 text-lg tracking-[0.2em] uppercase"
                autoComplete="off"
                autoCapitalize="characters"
                maxLength={8}
                {...formulario.register("codigo", { setValueAs: (v: string) => v.toUpperCase().replace(/[^A-Z0-9]/g, "") })}
              />
            </Campo>
            <Campo etiqueta="Últimos 4 dígitos de tu teléfono" error={errors.ultimos4?.message}>
              <Entrada className="h-12 text-lg tabular" inputMode="numeric" autoComplete="off" maxLength={4} {...formulario.register("ultimos4")} />
            </Campo>
            {bloqueo > 0 ? (
              <Alerta tono="peligro" titulo="Demasiados intentos">
                Por seguridad, espera <span className="font-semibold tabular">{cuentaRegresiva(bloqueo)}</span> para consultar de nuevo.
              </Alerta>
            ) : (
              error && (
                <Alerta tono="peligro" titulo={error.sinConexion ? "Sin conexión" : undefined}>
                  {error.message}
                  {typeof error.extra.intento === "number" && (
                    <span className="mt-1 block text-sm text-suave">
                      Intento {String(error.extra.intento)} de {String(error.extra.maximo)}
                    </span>
                  )}
                </Alerta>
              )
            )}
            <Boton type="submit" tamano="lg" cargando={consultar.isPending} disabled={bloqueo > 0} bloque>
              Consultar estado
            </Boton>
          </form>
        </Panel>

        <Panel titulo="¿Dónde encuentro mi código?">
          <p className="text-base text-suave">Te lo enviamos por WhatsApp y correo cuando dejaste tu equipo. Se ve así:</p>
          <div className="mt-3 flex gap-3 rounded-boton bg-superficie-2 p-4">
            <MessageSquareText size={20} className="mt-0.5 shrink-0 text-acento-texto" aria-hidden />
            <p className="text-base text-titulo">
              Hola. {cfg.data?.negocio ?? "DiagnostIA"} recibió tu laptop. Tu código de seguimiento es <span className="codigo text-acento-texto">K7M2Q9</span>.
            </p>
          </div>
        </Panel>
        <div className="flex gap-3 text-sm text-suave">
          <ShieldCheck size={20} className="shrink-0 text-acento-texto" aria-hidden />
          <p>
            Tus datos están protegidos. Pedimos los 4 últimos dígitos de tu teléfono para que solo tú veas tu reparación. No mostramos fotos ni datos completos del equipo.
          </p>
        </div>
      </div>
    </PublicoLayout>
  );
}
