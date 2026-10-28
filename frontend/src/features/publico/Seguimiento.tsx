import { zodResolver } from "@hookform/resolvers/zod";
import {
  ArrowRight,
  ChevronRight,
  FileText,
  Laptop,
  MessageCircle,
  Phone,
  Search,
  Settings,
  ShieldCheck,
  Ticket,
  type LucideIcon,
} from "lucide-react";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { useNavigate, useSearchParams } from "react-router";
import { z } from "zod";

import { ErrorApi } from "@/api/cliente";
import { useConfiguracionPublica, useConsultar } from "@/api/hooks";
import { Alerta, Boton, Campo, Entrada } from "@/design-system";
import { cuentaRegresiva } from "@/lib/formato";

import { PublicoLayout } from "./PublicoLayout";

const esquema = z.object({
  codigo: z
    .string()
    .trim()
    .regex(/^[A-Z0-9]{4,8}$/, "El código tiene de 4 a 8 letras y números."),
  ultimos4: z.string().regex(/^\d{4}$/, "Escribe los 4 últimos dígitos."),
});
type Datos = z.infer<typeof esquema>;

const PASOS: { icono: LucideIcon; titulo: string; texto: string }[] = [
  {
    icono: FileText,
    titulo: "Ingresa tu código",
    texto: "Escribe el código de seguimiento que te entregamos.",
  },
  { icono: Settings, titulo: "Revisa el progreso", texto: "Conoce en qué etapa se encuentra tu equipo." },
  {
    icono: ShieldCheck,
    titulo: "Responde si hay una orden",
    texto: "Acepta o rechaza la orden de trabajo cuando te la enviemos.",
  },
];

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
      onError: (e) =>
        e instanceof ErrorApi && e.estado === 429 && setBloqueo(Number(e.extra.segundos_restantes ?? 900)),
    }),
  );
  const error = consultar.error instanceof ErrorApi ? consultar.error : null;

  return (
    <PublicoLayout titulo="Consulta tu reparación" portada={<Portada />} amplio>
      {/*
        Distribucion:
        - menos de 1024 px: una columna, primero el formulario (la accion principal), luego pasos y codigo;
        - de 1024 a 1439 px: pasos a todo el ancho; debajo, codigo y formulario lado a lado;
        - desde 1440 px: pasos y codigo a la izquierda, formulario a la derecha (maqueta).
      */}
      <div className="grid gap-6 lg:grid-cols-2 lg:gap-8 2xl:grid-cols-[1.55fr_1fr] 2xl:grid-rows-[auto_1fr]">
        <ol className="order-2 flex flex-col gap-3 md:flex-row md:items-stretch lg:order-none lg:col-span-2 lg:row-start-1 2xl:col-span-1 2xl:col-start-1">
          {PASOS.map((paso, i) => (
            <li key={paso.titulo} className="flex flex-1 items-center gap-3">
              <TarjetaPaso numero={i + 1} {...paso} />
              {i < PASOS.length - 1 && (
                <ChevronRight size={20} className="hidden shrink-0 text-acento-texto md:block" aria-hidden />
              )}
            </li>
          ))}
        </ol>

        <section className="order-3 self-start rounded-panel border border-borde bg-superficie p-6 shadow-panel sm:p-8 lg:order-none lg:col-start-1 lg:row-start-2">
          <div className="flex items-center gap-4">
            <Laptop size={32} strokeWidth={1.5} className="shrink-0 text-titulo" aria-hidden />
            <h2 className="text-h2 font-bold text-titulo sm:text-h1 lg:text-h2 2xl:text-h1">
              ¿Dónde encuentro mi código?
            </h2>
          </div>
          <p className="mt-3 text-h3 text-suave">
            Te lo enviamos por WhatsApp y correo cuando dejaste tu equipo. Se ve así:
          </p>
          <div className="mt-5 flex items-start gap-4 rounded-panel bg-superficie-2 p-5 sm:p-6">
            <span className="flex size-12 shrink-0 items-center justify-center rounded-full bg-acento-suave text-acento-texto">
              <MessageCircle size={24} aria-hidden />
            </span>
            <p className="text-h3 leading-loose text-texto">
              Hola, {cfg.data?.negocio ?? "DiagnostIA"} recibió tu laptop. Tu código de seguimiento es{" "}
              <span className="codigo rounded-full bg-acento-suave px-3 py-1 text-acento-texto">K7M2Q9</span>.
            </p>
          </div>
        </section>

        <section className="order-1 self-start rounded-panel border border-borde bg-superficie p-6 shadow-tarjeta sm:p-8 lg:order-none lg:col-start-2 lg:row-start-2 2xl:row-span-2 2xl:row-start-1">
          <div className="flex items-start gap-4">
            <span className="flex size-12 shrink-0 items-center justify-center rounded-panel bg-linear-to-br from-acento to-acento-degradado text-white sm:size-14">
              <Search size={26} aria-hidden />
            </span>
            <div>
              <h2 className="text-h2 font-bold text-titulo sm:text-h1">Consultar estado</h2>
              <p className="mt-1 text-base text-suave">
                Ingresa los datos de tu equipo para ver su estado actual.
              </p>
            </div>
          </div>

          <form onSubmit={enviar} noValidate className="mt-6 flex flex-col gap-5">
            <Campo tamano="lg" etiqueta="Código de seguimiento" error={errors.codigo?.message}>
              <Entrada
                tamano="lg"
                className="codigo uppercase placeholder:font-sans placeholder:font-normal placeholder:tracking-normal placeholder:normal-case"
                placeholder="Ejemplo: K7M2Q9"
                icono={<Ticket size={20} />}
                autoComplete="off"
                autoCapitalize="characters"
                maxLength={8}
                {...formulario.register("codigo", {
                  setValueAs: (v: string) => v.toUpperCase().replace(/[^A-Z0-9]/g, ""),
                })}
              />
            </Campo>
            <Campo tamano="lg" etiqueta="Últimos 4 dígitos de tu teléfono" error={errors.ultimos4?.message}>
              <Entrada
                tamano="lg"
                className="tabular"
                placeholder="Ejemplo: 1234"
                icono={<Phone size={20} />}
                inputMode="numeric"
                autoComplete="off"
                maxLength={4}
                {...formulario.register("ultimos4")}
              />
            </Campo>
            {bloqueo > 0 ? (
              <Alerta tono="peligro" titulo="Demasiados intentos">
                Por seguridad, espera{" "}
                <span className="font-semibold tabular">{cuentaRegresiva(bloqueo)}</span> para consultar de
                nuevo.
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
            <Boton
              type="submit"
              tamano="lg"
              icono={Search}
              iconoDerecha={ArrowRight}
              cargando={consultar.isPending}
              disabled={bloqueo > 0}
              bloque
              className="bg-linear-to-r from-acento to-acento-degradado"
            >
              Consultar estado
            </Boton>
          </form>

          <div className="mt-6 flex gap-3 rounded-panel bg-superficie-2 p-4 text-sm text-suave">
            <ShieldCheck size={22} className="shrink-0 text-acento-texto" aria-hidden />
            <p>
              Tus datos están protegidos. Pedimos los 4 últimos dígitos de tu teléfono para que solo tú veas
              tu reparación. No mostramos fotos ni datos completos del equipo.
            </p>
          </div>
        </section>
      </div>
    </PublicoLayout>
  );
}

function TarjetaPaso({
  numero,
  icono: Icono,
  titulo,
  texto,
}: {
  numero: number;
  icono: LucideIcon;
  titulo: string;
  texto: string;
}) {
  return (
    <div className="flex h-full flex-1 gap-4 rounded-panel border border-borde bg-superficie p-5 shadow-panel">
      <span className="flex size-11 shrink-0 items-center justify-center rounded-full bg-acento-suave text-h2 font-bold text-acento-texto">
        {numero}
      </span>
      <div>
        <Icono size={24} className="text-acento-texto" aria-hidden />
        <p className="mt-2 text-h2 font-bold text-titulo">{titulo}</p>
        <p className="mt-2 text-sm text-suave">{texto}</p>
      </div>
    </div>
  );
}

/** Franja superior a todo el ancho: titulo, texto de apoyo e ilustracion de una placa de circuito. */
function Portada() {
  return (
    <section className="relative overflow-hidden bg-linear-to-r from-panel-marca-2 to-panel-marca text-white">
      <IlustracionPlaca />
      <div
        className="pointer-events-none absolute -top-24 -left-24 size-64 rounded-full bg-white/5"
        aria-hidden
      />
      <div className="relative mx-auto max-w-portal px-4 py-10 sm:px-8 sm:py-16">
        <div className="max-w-xl">
          <h1 className="text-h1 font-bold !text-white sm:text-display">
            Consulta el estado de tu reparación
          </h1>
          <p className="mt-3 text-h2 font-normal text-white/90">
            Mira en qué etapa está tu equipo, sin llamar ni ir al local.
          </p>
        </div>
      </div>
    </section>
  );
}

const PATAS_LATERALES = [90, 115, 140, 165, 190, 215];
const PATAS_HORIZONTALES = [440, 465, 490, 515, 540];

/** Placa de circuito dibujada (chips, pistas y nodos) con una curva cian al borde; decorativa. */
function IlustracionPlaca() {
  return (
    <svg
      viewBox="0 0 900 300"
      preserveAspectRatio="xMaxYMid slice"
      className="pointer-events-none absolute inset-y-0 right-0 hidden h-full w-1/2 text-cian lg:block xl:w-3/5"
      aria-hidden
    >
      <defs>
        <linearGradient id="placa-desvanecer" x1="0" x2="1" y1="0" y2="0">
          <stop offset="0" stopColor="white" stopOpacity="0" />
          <stop offset="0.35" stopColor="white" stopOpacity="1" />
        </linearGradient>
        <mask id="placa-mascara">
          <rect width="900" height="300" fill="url(#placa-desvanecer)" />
        </mask>
        <linearGradient id="placa-curva" x1="0" x2="1" y1="0" y2="1">
          <stop offset="0" stopColor="var(--dg-marca-cian)" stopOpacity="0.9" />
          <stop offset="1" stopColor="var(--dg-marca-cian)" stopOpacity="0.4" />
        </linearGradient>
      </defs>
      <g
        mask="url(#placa-mascara)"
        fill="none"
        stroke="currentColor"
        strokeLinecap="round"
        strokeLinejoin="round"
      >
        <g strokeWidth="1.5" strokeOpacity="0.45">
          <path d="M150 60 H300 L330 90 H420" />
          <path d="M120 120 H260 L290 150 H420" />
          <path d="M160 200 H330 L360 170 H420" />
          <path d="M200 250 H380 L410 220 H470" />
          <path d="M560 90 H640 L670 60 H760" />
          <path d="M560 150 H700 L730 180 H820" />
          <path d="M520 230 V270 H690" />
          <path d="M600 30 V60" />
        </g>
        <g fill="currentColor" stroke="none" fillOpacity="0.8">
          <circle cx="150" cy="60" r="4" />
          <circle cx="120" cy="120" r="4" />
          <circle cx="160" cy="200" r="4" />
          <circle cx="200" cy="250" r="4" />
          <circle cx="760" cy="60" r="4" />
          <circle cx="820" cy="180" r="4" />
          <circle cx="690" cy="270" r="4" />
        </g>
        <rect
          x="420"
          y="70"
          width="140"
          height="160"
          rx="10"
          fill="white"
          fillOpacity="0.06"
          strokeOpacity="0.7"
          strokeWidth="2"
        />
        <rect
          x="445"
          y="95"
          width="90"
          height="110"
          rx="6"
          fill="currentColor"
          fillOpacity="0.15"
          strokeOpacity="0.5"
        />
        <g strokeOpacity="0.6" strokeWidth="2">
          {PATAS_LATERALES.map((y) => (
            <path key={`i${y}`} d={`M408 ${y} H420 M560 ${y} H572`} />
          ))}
          {PATAS_HORIZONTALES.map((x) => (
            <path key={`h${x}`} d={`M${x} 58 V70 M${x} 230 V242`} />
          ))}
        </g>
        <rect
          x="250"
          y="15"
          width="70"
          height="30"
          rx="4"
          fill="white"
          fillOpacity="0.05"
          strokeOpacity="0.5"
        />
        <rect
          x="620"
          y="200"
          width="60"
          height="40"
          rx="4"
          fill="white"
          fillOpacity="0.05"
          strokeOpacity="0.5"
        />
        <rect
          x="680"
          y="100"
          width="44"
          height="26"
          rx="3"
          fill="white"
          fillOpacity="0.05"
          strokeOpacity="0.5"
        />
        <circle cx="490" cy="150" r="22" fill="currentColor" fillOpacity="0.25" stroke="none" />
      </g>
      <path d="M900 0 V300 H760 C840 240 880 140 900 0 Z" fill="url(#placa-curva)" />
    </svg>
  );
}
