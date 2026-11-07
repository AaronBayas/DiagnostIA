/** Detalle del analisis de IA (v1.3): diagnostico general, evidencia por foto y pasos de reparacion por fase. */

import { AlertTriangle, Camera, ListChecks, ShieldCheck, Wrench } from "lucide-react";
import type { ReactNode } from "react";

import type { DetalleIA, PasoReparacion } from "@/api/tipos";
import { Insignia } from "@/design-system";
import type { Tono } from "@/design-system/Insignias";

const COINCIDENCIA: Record<DetalleIA["coincidencia_con_reporte"], { texto: string; tono: Tono }> = {
  CONFIRMA: { texto: "Confirma el daño reportado", tono: "exito" },
  PARCIAL: { texto: "Coincide en parte con el daño reportado", tono: "advertencia" },
  CONTRADICE: { texto: "No coincide con el daño reportado", tono: "peligro" },
  NO_CONCLUYENTE: { texto: "No permite confirmar el daño reportado", tono: "neutro" },
};

const RELACION: Record<
  DetalleIA["observaciones_imagenes"][number]["relacion"],
  { texto: string; tono: Tono }
> = {
  CONFIRMA: { texto: "Confirma", tono: "exito" },
  CONTRADICE: { texto: "Contradice", tono: "peligro" },
  NO_CONCLUYENTE: { texto: "No concluyente", tono: "neutro" },
};

const PROBABILIDAD: Record<
  DetalleIA["causas_probables"][number]["probabilidad"],
  { texto: string; tono: Tono }
> = {
  ALTA: { texto: "Alta", tono: "peligro" },
  MEDIA: { texto: "Media", tono: "advertencia" },
  BAJA: { texto: "Baja", tono: "neutro" },
};

const FASES: { fase: PasoReparacion["fase"]; titulo: string }[] = [
  { fase: "COMPROBACION", titulo: "Comprobación" },
  { fase: "REPARACION", titulo: "Reparación" },
  { fase: "PRUEBA_FINAL", titulo: "Prueba final" },
];

const DIFICULTAD = { BAJA: "Baja", MEDIA: "Media", ALTA: "Alta" } as const;

function Bloque({ titulo, icono, children }: { titulo: string; icono?: ReactNode; children: ReactNode }) {
  return (
    <section>
      <h4 className="eyebrow flex items-center gap-1.5 text-suave">
        {icono}
        {titulo}
      </h4>
      <div className="mt-1.5">{children}</div>
    </section>
  );
}

function Lista({ elementos }: { elementos: string[] }) {
  return (
    <ul className="list-disc pl-5 text-base text-titulo">
      {elementos.map((e) => (
        <li key={e}>{e}</li>
      ))}
    </ul>
  );
}

export function DetalleAnalisis({ detalle, danio }: { detalle: DetalleIA; danio: string | null }) {
  const coincidencia = COINCIDENCIA[detalle.coincidencia_con_reporte];
  let numero = 0;
  return (
    <div className="flex flex-col gap-5">
      <Bloque titulo="Diagnóstico general">
        <p className="text-base text-titulo">{detalle.diagnostico_general}</p>
        <div className="mt-2 flex flex-wrap items-center gap-2">
          <Insignia tono={coincidencia.tono}>{coincidencia.texto}</Insignia>
        </div>
      </Bloque>

      <Bloque titulo="Daño sugerido">
        <p className="text-base font-medium text-titulo">{danio}</p>
      </Bloque>

      {detalle.observaciones_imagenes.length > 0 && (
        <Bloque titulo="Lo que se ve en cada foto" icono={<Camera size={14} aria-hidden />}>
          <ul className="flex flex-col gap-2">
            {detalle.observaciones_imagenes.map((o) => (
              <li key={o.foto} className="rounded-boton border border-borde-suave bg-superficie-2 px-3 py-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-sm font-semibold text-titulo">{o.foto}</span>
                  <Insignia tono={RELACION[o.relacion].tono}>{RELACION[o.relacion].texto}</Insignia>
                </div>
                <p className="mt-1 text-base text-titulo">{o.observacion}</p>
              </li>
            ))}
          </ul>
        </Bloque>
      )}

      {detalle.causas_probables.length > 0 && (
        <Bloque titulo="Posibles causas">
          <ol className="flex flex-col gap-2">
            {detalle.causas_probables.map((c) => (
              <li key={c.causa} className="flex flex-col gap-0.5">
                <span className="flex flex-wrap items-center gap-2 text-base text-titulo">
                  {c.causa}
                  <Insignia tono={PROBABILIDAD[c.probabilidad].tono}>
                    Probabilidad {PROBABILIDAD[c.probabilidad].texto.toLowerCase()}
                  </Insignia>
                </span>
                <span className="text-sm text-suave">{c.evidencia}</span>
              </li>
            ))}
          </ol>
        </Bloque>
      )}

      <Bloque titulo="Procedimiento de reparación" icono={<ListChecks size={14} aria-hidden />}>
        <p className="text-sm text-suave">Dificultad: {DIFICULTAD[detalle.dificultad]}</p>
        {detalle.advertencias.length > 0 && (
          <div className="mt-2 rounded-boton border border-borde-suave bg-advertencia-fondo px-3 py-2">
            <p className="flex items-center gap-1.5 text-sm font-semibold text-advertencia">
              <AlertTriangle size={14} aria-hidden /> Seguridad
            </p>
            <Lista elementos={detalle.advertencias} />
          </div>
        )}
        {(detalle.herramientas.length > 0 || detalle.repuestos_posibles.length > 0) && (
          <div className="mt-3 grid gap-3 sm:grid-cols-2">
            {detalle.herramientas.length > 0 && (
              <div>
                <p className="flex items-center gap-1.5 text-sm font-semibold text-titulo">
                  <Wrench size={14} aria-hidden /> Herramientas y materiales
                </p>
                <Lista elementos={detalle.herramientas} />
              </div>
            )}
            {detalle.repuestos_posibles.length > 0 && (
              <div>
                <p className="text-sm font-semibold text-titulo">Repuestos posibles</p>
                <Lista elementos={detalle.repuestos_posibles} />
              </div>
            )}
          </div>
        )}
        {FASES.map(({ fase, titulo }) => {
          const pasos = detalle.pasos.filter((p) => p.fase === fase);
          if (pasos.length === 0) return null;
          return (
            <div key={fase} className="mt-4">
              <p className="text-sm font-semibold tracking-wide text-acento-texto uppercase">{titulo}</p>
              <ol className="mt-2 flex flex-col gap-3">
                {pasos.map((p) => {
                  numero += 1;
                  return (
                    <li key={`${fase}-${numero}`} className="flex gap-3">
                      <span
                        aria-hidden
                        className="mt-0.5 inline-flex size-6 shrink-0 items-center justify-center rounded-full bg-acento-suave text-sm font-semibold text-acento-texto"
                      >
                        {numero}
                      </span>
                      <div className="flex min-w-0 flex-col gap-1">
                        <p className="font-semibold text-titulo">
                          <span className="sr-only">Paso {numero}: </span>
                          {p.titulo}
                        </p>
                        <p className="text-base text-titulo">{p.detalle}</p>
                        {p.herramientas.length > 0 && (
                          <p className="text-sm text-suave">Herramientas: {p.herramientas.join(", ")}</p>
                        )}
                        {p.precaucion && (
                          <p className="flex items-start gap-1.5 text-sm text-advertencia">
                            <AlertTriangle size={14} className="mt-0.5 shrink-0" aria-hidden /> {p.precaucion}
                          </p>
                        )}
                        {p.verificacion && (
                          <p className="flex items-start gap-1.5 text-sm text-exito">
                            <ShieldCheck size={14} className="mt-0.5 shrink-0" aria-hidden /> {p.verificacion}
                          </p>
                        )}
                      </div>
                    </li>
                  );
                })}
              </ol>
            </div>
          );
        })}
      </Bloque>

      {detalle.limitaciones && (
        <Bloque titulo="Límites de este análisis">
          <p className="text-base text-titulo">{detalle.limitaciones}</p>
        </Bloque>
      )}
    </div>
  );
}
