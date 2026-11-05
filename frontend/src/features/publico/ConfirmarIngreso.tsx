import { CheckCircle2, Clock, Phone, XCircle } from "lucide-react";
import { useState } from "react";
import { useParams } from "react-router";

import { useAceptarIngreso, useConfirmacionPublica } from "@/api/hooks";
import type { ConfirmacionPublica } from "@/api/tipos";
import { Alerta, Boton, Casilla, Cargando, DatoFila, EstadoError, EstadoVacio, Panel } from "@/design-system";
import { fechaHora } from "@/lib/formato";

import { BotonWhatsApp, PublicoLayout } from "./PublicoLayout";

export default function ConfirmarIngreso() {
  const { token = "" } = useParams();
  const consulta = useConfirmacionPublica(token);
  const aceptar = useAceptarIngreso(token);
  const [acepta, setAcepta] = useState(false);

  return (
    <PublicoLayout titulo="Confirma el ingreso de tu equipo">
      <div className="mx-auto max-w-2xl">
        {consulta.isLoading && <Cargando />}
        {consulta.error && (
          <EstadoVacio
            icono={XCircle}
            titulo="Este enlace no es válido"
            descripcion="Pudo ser reemplazado por uno nuevo. Revisa el último correo que te enviamos o pide al técnico que te lo envíe de nuevo."
            accion={<BotonWhatsApp />}
          />
        )}
        {consulta.data && aceptar.isSuccess && <Exito />}
        {consulta.data && !aceptar.isSuccess && consulta.data.estado !== "PENDIENTE" && <EstadoFinal c={consulta.data} />}
        {consulta.data && !aceptar.isSuccess && consulta.data.estado === "PENDIENTE" && (
          <div className="flex flex-col gap-4">
            <div>
              <h1 className="text-h1">Confirma el ingreso de tu equipo</h1>
              <p className="mt-1 text-base text-suave">Revisa que los datos estén bien. Al aceptar, autorizas que recibamos tu equipo en {consulta.data.taller.negocio}.</p>
            </div>
            <Resumen c={consulta.data} />
            <Panel titulo="Términos y condiciones" subtitulo={consulta.data.terminos ? `Versión ${consulta.data.terminos.version}` : undefined}>
              <div tabIndex={0} aria-label="Texto de los términos y condiciones" className="max-h-72 overflow-y-auto rounded-boton border border-borde-suave bg-superficie-2 p-4 text-base whitespace-pre-line">
                {consulta.data.terminos?.contenido}
              </div>
            </Panel>
            <Panel>
              <Casilla
                etiqueta="Leí y acepto los términos y condiciones y autorizo el tratamiento de mis datos para este servicio"
                checked={acepta}
                onChange={(e) => setAcepta(e.target.checked)}
              />
              {aceptar.error && (
                <div className="mt-3">
                  <Alerta tono="peligro">{aceptar.error.message}</Alerta>
                </div>
              )}
              <Boton className="mt-4" tamano="lg" bloque icono={CheckCircle2} disabled={!acepta} cargando={aceptar.isPending} onClick={() => aceptar.mutate()}>
                Aceptar ingreso del equipo
              </Boton>
              <p className="mt-4 text-sm text-suave">Si algún dato no es correcto, avisa al técnico antes de aceptar.</p>
              <div className="mt-3">
                <BotonWhatsApp bloque />
              </div>
            </Panel>
          </div>
        )}
      </div>
    </PublicoLayout>
  );
}

function Resumen({ c }: { c: ConfirmacionPublica }) {
  return (
    <div className="grid gap-4 sm:grid-cols-2">
      <Panel titulo="Tus datos">
        <dl>
          <DatoFila etiqueta="Nombre">{c.cliente}</DatoFila>
          <DatoFila etiqueta="Teléfono">{c.telefono}</DatoFila>
          <DatoFila etiqueta="Correo">{c.correo}</DatoFila>
        </dl>
      </Panel>
      <Panel titulo="Tu equipo">
        <dl>
          <DatoFila etiqueta="Tipo">{c.equipo?.tipo}</DatoFila>
          <DatoFila etiqueta="Marca">{c.equipo?.marca}</DatoFila>
          <DatoFila etiqueta="Modelo">{c.equipo?.modelo ?? "No indicado"}</DatoFila>
          <DatoFila etiqueta="Color">{c.equipo?.color ?? "No indicado"}</DatoFila>
          <DatoFila etiqueta="Serial">{c.equipo?.serial ?? "No registrado"}</DatoFila>
        </dl>
      </Panel>
      <Panel titulo="Lo que nos contaste" className="sm:col-span-2">
        <dl>
          {c.danio && <DatoFila etiqueta="Daño reportado">{c.danio}</DatoFila>}
          <DatoFila etiqueta="Síntomas">{c.sintomas}</DatoFila>
          <DatoFila etiqueta="Estado físico">{c.condicion ?? "Sin observaciones"}</DatoFila>
          <DatoFila etiqueta="Accesorios">{c.accesorios ?? "Ninguno"}</DatoFila>
          <DatoFila etiqueta="Técnico responsable">{c.tecnico}</DatoFila>
          <DatoFila etiqueta="Fecha">{fechaHora(c.fecha)}</DatoFila>
          <DatoFila etiqueta="Este enlace vence">{fechaHora(c.fecha_expiracion)}</DatoFila>
        </dl>
      </Panel>
    </div>
  );
}

function Exito() {
  return (
    <EstadoVacio
      icono={CheckCircle2}
      titulo="Listo. Autorizaste el ingreso."
      descripcion="En unos minutos recibirás tu código de seguimiento por WhatsApp y correo."
    />
  );
}

function EstadoFinal({ c }: { c: ConfirmacionPublica }) {
  const textos = {
    ACEPTADA: { icono: CheckCircle2, titulo: "Ya aceptaste este ingreso", descripcion: "Recibirás tu código de seguimiento por WhatsApp y correo." },
    EXPIRADA: { icono: Clock, titulo: "Este enlace venció", descripcion: "Pide al técnico que te lo envíe de nuevo." },
    ANULADA: { icono: XCircle, titulo: "Este enlace fue anulado", descripcion: "El técnico corrigió los datos. Revisa el correo más reciente." },
  } as const;
  const t = textos[c.estado as keyof typeof textos];
  return (
    <EstadoVacio
      icono={t.icono}
      titulo={t.titulo}
      descripcion={
        <>
          {t.descripcion}
          <span className="mt-2 flex items-center justify-center gap-1.5">
            <Phone size={14} aria-hidden /> {c.taller.negocio}: {c.taller.telefono}
          </span>
        </>
      }
      accion={<BotonWhatsApp />}
    />
  );
}

export { EstadoError };
