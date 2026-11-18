import { ArrowLeft, UserCog } from "lucide-react";
import { useState } from "react";
import { Link, Navigate, useLocation, useParams } from "react-router";

import { useDetalleAdmin, useDisponiblesAdmin, useReasignar } from "@/api/hooks";
import type { DetalleCompleto } from "@/api/tipos";
import {
  Alerta,
  Boton,
  Campo,
  Cargando,
  EstadoError,
  InsigniaEstado,
  Modal,
  Panel,
  Pestanas,
  Selector,
  Stepper,
  useAvisos,
} from "@/design-system";
import {
  BannerCancelacion,
  GaleriaFotos,
  HistorialAnalisis,
  RegistroAvisos,
  TarjetaAnalisis,
  TarjetasResumen,
  VistaDiagnosticoFinal,
  VistaHistorial,
  VistaOrdenes,
} from "@/features/shared/detalle";
import { fechaHora } from "@/lib/formato";

export const PESTANAS = [
  { id: "resumen", texto: "Resumen" },
  { id: "fotos", texto: "Fotos" },
  { id: "diagnostico-ia", texto: "Diagnóstico IA" },
  { id: "diagnostico-final", texto: "Diagnóstico final" },
  { id: "orden-trabajo", texto: "Orden de trabajo" },
  { id: "notificaciones", texto: "Notificaciones" },
  { id: "historial", texto: "Historial" },
];

export default function DetalleAdmin() {
  const { codigo = "", pestana } = useParams();
  const ubicacion = useLocation();
  const consulta = useDetalleAdmin(codigo);
  const volver = (ubicacion.state as { volver?: string } | null)?.volver ?? "/admin/tickets";
  if (!pestana) return <Navigate to={`/admin/tickets/${codigo}/resumen`} replace state={ubicacion.state} />;
  if (consulta.isLoading) return <Cargando />;
  if (consulta.error) return <EstadoError error={consulta.error} alReintentar={() => void consulta.refetch()} />;
  const d = consulta.data as DetalleCompleto;
  const t = d.resumen;
  return (
    <>
      <Link to={volver} className="mb-2 inline-flex min-h-11 items-center gap-1.5 text-sm font-medium text-acento-texto hover:underline">
        <ArrowLeft size={16} aria-hidden /> Volver a tickets
      </Link>
      <div className="mb-5 flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-h1">
            Ticket <span className="codigo">{t.codigo}</span>
          </h1>
          <p className="mt-1 text-base text-suave">
            {t.equipo.tipo} {t.equipo.marca} {t.equipo.modelo ?? ""} · Ingresó el {fechaHora(t.fecha_ingreso)}
          </p>
        </div>
        <div className="flex items-center gap-3">
          <InsigniaEstado estado={t.estado} />
          {t.permisos.reasignar.permitido && <Reasignar detalle={d} />}
        </div>
      </div>
      <div className="flex flex-col gap-4">
        <BannerCancelacion t={t} />
        <Panel>
          <Stepper etapas={t.etapas} actual={t.estado} />
        </Panel>
        <Pestanas pestanas={PESTANAS} base={`/admin/tickets/${codigo}`} etiqueta="Secciones del ticket" />
        <Seccion d={d} pestana={pestana} />
      </div>
    </>
  );
}

function Seccion({ d, pestana }: { d: DetalleCompleto; pestana: string }) {
  switch (pestana) {
    case "fotos":
      return <GaleriaFotos t={d.resumen} />;
    case "diagnostico-ia":
      return (
        <div className="flex flex-col gap-4">
          {d.diagnosticos_ia.length === 0 && <Alerta tono="info">El técnico aún no solicitó análisis de IA.</Alerta>}
          {d.diagnosticos_ia.map((x) => (
            <TarjetaAnalisis key={x.id} d={x} />
          ))}
          <HistorialAnalisis lista={d.diagnosticos_ia} />
        </div>
      );
    case "diagnostico-final":
      return <VistaDiagnosticoFinal final={d.diagnostico_final} />;
    case "orden-trabajo":
      return <VistaOrdenes ordenes={d.ordenes} />;
    case "notificaciones":
      return <RegistroAvisos avisos={d.notificaciones} />;
    case "historial":
      return <VistaHistorial h={d.historial} base="/admin/tickets" />;
    default:
      return <TarjetasResumen t={d.resumen} />;
  }
}

function Reasignar({ detalle }: { detalle: DetalleCompleto }) {
  const [abierto, setAbierto] = useState(false);
  const [elegido, setElegido] = useState("");
  const t = detalle.resumen;
  const disponibles = useDisponiblesAdmin(abierto ? t.tipo_id : undefined);
  const reasignar = useReasignar(t.codigo);
  const avisos = useAvisos();
  const opciones = disponibles.data?.filter((x) => x.id !== t.tecnico.id) ?? [];
  return (
    <>
      <Boton variante="secundario" icono={UserCog} onClick={() => setAbierto(true)}>
        Reasignar técnico
      </Boton>
      <Modal
        abierto={abierto}
        alCerrar={() => setAbierto(false)}
        titulo="Reasignar técnico"
        descripcion={`Responsable actual: ${t.tecnico.nombre}. Solo aparecen técnicos activos con la especialidad ${t.equipo.tipo}.`}
        pie={
          <>
            <Boton variante="secundario" onClick={() => setAbierto(false)}>
              Cancelar
            </Boton>
            <Boton
              disabled={!elegido}
              cargando={reasignar.isPending}
              onClick={() =>
                reasignar.mutate(Number(elegido), {
                  onSuccess: () => {
                    setAbierto(false);
                    avisos.mostrar("Ticket reasignado. Avisamos al nuevo técnico.");
                  },
                })
              }
            >
              Confirmar reasignación
            </Boton>
          </>
        }
      >
        <Campo etiqueta="Nuevo técnico responsable">
          <Selector value={elegido} onChange={(e) => setElegido(e.target.value)}>
            <option value="">Elige un técnico</option>
            {opciones.map((x) => (
              <option key={x.id} value={x.id}>
                {x.nombre} · {x.tickets_activos} activos
              </option>
            ))}
          </Selector>
        </Campo>
        {disponibles.data && opciones.length === 0 && <p className="mt-3 text-sm text-suave">No hay otros técnicos con esa especialidad.</p>}
        {reasignar.error && (
          <div className="mt-3">
            <Alerta tono="peligro">{reasignar.error.message}</Alerta>
          </div>
        )}
      </Modal>
    </>
  );
}
