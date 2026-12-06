import { ArrowLeft, ArrowRight, CalendarClock } from "lucide-react";
import { createContext, useContext, useState } from "react";
import { Link, Navigate, useParams } from "react-router";

import { useAvanzarEstado, useGuardarFechas, useTicket } from "@/api/hooks";
import type { TicketDetalle } from "@/api/tipos";
import { Alerta, AreaTexto, Boton, Campo, Cargando, Entrada, EstadoError, InsigniaEstado, Modal, Panel, Pestanas, Stepper, useAvisos } from "@/design-system";
import { PESTANAS } from "@/features/admin/DetalleTicket";
import { BannerCancelacion, GaleriaFotos, TarjetasResumen } from "@/features/shared/detalle";
import { NOMBRE_ESTADO } from "@/lib/estados";
import { aEntradaLocal, deEntradaLocal } from "@/lib/formato";

import { PestanaAvisos, PestanaDiagnosticoFinal, PestanaHistorial, PestanaIA, PestanaOrden } from "./pestanas";
import { tienePalabras, MENSAJE_DESCRIBIR } from "@/lib/validaciones";

export type BorradorFinal = { danio: string; procedimiento: string; dia_id: number; enfocar: boolean; aviso: boolean } | null;
type ContextoDetalle = { borrador: BorradorFinal; setBorrador: (b: BorradorFinal) => void };
const Contexto = createContext<ContextoDetalle>({ borrador: null, setBorrador: () => undefined });
export const useBorradorFinal = () => useContext(Contexto);

export default function DetalleTecnico() {
  const { codigo = "", pestana } = useParams();
  const consulta = useTicket(codigo);
  const [borrador, setBorrador] = useState<BorradorFinal>(null);
  if (!pestana) return <Navigate to={`/tecnico/tickets/${codigo}/resumen`} replace />;
  if (consulta.isLoading) return <Cargando />;
  if (consulta.error || !consulta.data) return <EstadoError error={consulta.error} alReintentar={() => void consulta.refetch()} />;
  const t = consulta.data;
  return (
    <Contexto.Provider value={{ borrador, setBorrador }}>
      <Link to="/tecnico/tickets" className="mb-2 inline-flex min-h-11 items-center gap-1.5 text-sm font-medium text-acento-texto hover:underline">
        <ArrowLeft size={16} aria-hidden /> Volver a tickets
      </Link>
      <div className="mb-5 flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-h1">
            Ticket <span className="codigo">{t.codigo}</span>
          </h1>
          <p className="mt-1 flex flex-wrap items-center gap-2 text-base text-suave">
            {t.equipo.tipo} {t.equipo.marca} {t.equipo.modelo ?? ""}
            {t.equipo.serial && <span className="codigo text-sm">· {t.equipo.serial}</span>}
            <InsigniaEstado estado={t.estado} />
          </p>
        </div>
        <AvanzarEstado t={t} />
      </div>
      <div className="flex flex-col gap-4">
        <BannerCancelacion t={t} />
        <Panel>
          <Stepper etapas={t.etapas} actual={t.estado} />
        </Panel>
        <Pestanas pestanas={PESTANAS} base={`/tecnico/tickets/${codigo}`} etiqueta="Secciones del ticket" />
        <Seccion t={t} pestana={pestana} />
      </div>
    </Contexto.Provider>
  );
}

function Seccion({ t, pestana }: { t: TicketDetalle; pestana: string }) {
  switch (pestana) {
    case "fotos":
      return <GaleriaFotos t={t} />;
    case "diagnostico-ia":
      return <PestanaIA t={t} />;
    case "diagnostico-final":
      return <PestanaDiagnosticoFinal t={t} />;
    case "orden-trabajo":
      return <PestanaOrden t={t} />;
    case "notificaciones":
      return <PestanaAvisos t={t} />;
    case "historial":
      return <PestanaHistorial t={t} />;
    default:
      return <TarjetasResumen t={t} accionFechas={t.permisos.editar_fechas.permitido && <EditarFechas t={t} />} />;
  }
}

function AvanzarEstado({ t }: { t: TicketDetalle }) {
  const [abierto, setAbierto] = useState(false);
  const [nota, setNota] = useState("");
  const notaInvalida = Boolean(nota.trim()) && !tienePalabras(nota, 2);
  const avanzar = useAvanzarEstado(t.codigo);
  const avisos = useAvisos();
  const siguiente = t.permisos.siguiente_estado;
  if (t.estado === "LISTO" || t.estado === "CANCELADO" || !siguiente) return null;
  const permiso = t.permisos.avanzar;
  return (
    <div className="flex max-w-xs flex-col items-end gap-1">
      <Boton icono={ArrowRight} disabled={!permiso.permitido} aria-describedby="motivo-avance" onClick={() => setAbierto(true)}>
        Avanzar estado
      </Boton>
      {!permiso.permitido && permiso.motivo && (
        <p id="motivo-avance" className="text-right text-sm text-suave">
          {permiso.motivo}
        </p>
      )}
      <Modal
        abierto={abierto}
        alCerrar={() => setAbierto(false)}
        titulo={`Avanzar a ${NOMBRE_ESTADO[siguiente]}`}
        descripcion="El cliente recibirá un aviso por WhatsApp con el nuevo estado."
        ancho="sm"
        pie={
          <>
            <Boton variante="secundario" onClick={() => setAbierto(false)}>
              Cancelar
            </Boton>
            <Boton
              cargando={avanzar.isPending}
              disabled={notaInvalida}
              onClick={() =>
                avanzar.mutate(nota.trim() || null, {
                  onSuccess: () => {
                    setAbierto(false);
                    setNota("");
                    avisos.mostrar(`El ticket pasó a ${NOMBRE_ESTADO[siguiente]}`);
                  },
                })
              }
            >
              Confirmar avance
            </Boton>
          </>
        }
      >
        <Campo etiqueta="Nota" opcional error={notaInvalida ? MENSAJE_DESCRIBIR : undefined}>
          <AreaTexto rows={3} value={nota} onChange={(e) => setNota(e.target.value)} maxLength={1000} />
        </Campo>
        {avanzar.error && (
          <div className="mt-3">
            <Alerta tono="peligro">{avanzar.error.message}</Alerta>
          </div>
        )}
      </Modal>
    </div>
  );
}

const ETAPAS_EDITABLES = ["DIAGNOSTICO", "EN_REPARACION", "PRUEBAS", "LISTO"] as const;

function EditarFechas({ t }: { t: TicketDetalle }) {
  const [abierto, setAbierto] = useState(false);
  const inicial = () =>
    Object.fromEntries(ETAPAS_EDITABLES.map((e) => [e, aEntradaLocal(t.etapas.find((x) => x.estado === e)?.fecha_estimada)])) as Record<(typeof ETAPAS_EDITABLES)[number], string>;
  const [valores, setValores] = useState(inicial);
  const guardar = useGuardarFechas(t.codigo);
  const avisos = useAvisos();
  const ordenadas = ETAPAS_EDITABLES.map((e) => valores[e]);
  const crecientes = ordenadas.every((v, i) => v && (i === 0 || v > ordenadas[i - 1]));
  return (
    <>
      <Boton variante="secundario" tamano="sm" icono={CalendarClock} onClick={() => (setValores(inicial()), setAbierto(true))}>
        Editar fechas
      </Boton>
      <Modal
        abierto={abierto}
        alCerrar={() => setAbierto(false)}
        titulo="Fechas estimadas"
        descripcion="El cliente ve estas fechas en el portal. Deben ser crecientes."
        pie={
          <>
            <Boton variante="secundario" onClick={() => setAbierto(false)}>
              Cancelar
            </Boton>
            <Boton
              disabled={!crecientes}
              cargando={guardar.isPending}
              onClick={() =>
                guardar.mutate(
                  Object.fromEntries(ETAPAS_EDITABLES.map((e) => [e, deEntradaLocal(valores[e])])) as Record<(typeof ETAPAS_EDITABLES)[number], string>,
                  { onSuccess: () => (setAbierto(false), avisos.mostrar("Fechas actualizadas")) },
                )
              }
            >
              Guardar
            </Boton>
          </>
        }
      >
        <div className="grid gap-4 sm:grid-cols-2">
          {ETAPAS_EDITABLES.map((e) => (
            <Campo key={e} etiqueta={NOMBRE_ESTADO[e]}>
              <Entrada type="datetime-local" value={valores[e]} onChange={(ev) => setValores((v) => ({ ...v, [e]: ev.target.value }))} />
            </Campo>
          ))}
        </div>
        {!crecientes && (
          <p role="alert" className="mt-3 text-sm text-peligro">
            Cada fecha debe ser posterior a la anterior.
          </p>
        )}
        {guardar.error && (
          <div className="mt-3">
            <Alerta tono="peligro">{guardar.error.message}</Alerta>
          </div>
        )}
      </Modal>
    </>
  );
}
