/** Tecnico responsable del ingreso: siempre quien lo registra, y solo si tiene la especialidad del tipo (v1.12). */

import { useEffect } from "react";

import type { TecnicoDisponible } from "@/api/tipos";
import { Alerta, Campo, Entrada } from "@/design-system";

type Props = {
  tipoElegido: boolean;
  disponibles: TecnicoDisponible[] | undefined;
  valor: string;
  alCambiar: (valor: string) => void;
  error?: string;
};

const texto = (t: TecnicoDisponible) => `${t.nombre}${t.es_usted ? " (tú)" : ""} · ${t.tickets_activos} activos`;

/** "Ana", "Ana o Luis", "Ana, Luis o Rosa". */
function enLista(nombres: string[]): string {
  return nombres.length < 2 ? (nombres[0] ?? "") : `${nombres.slice(0, -1).join(", ")} o ${nombres.at(-1)}`;
}

/** Aviso para quien no tiene la especialidad: no puede elegir a otro tecnico, el ingreso lo hace quien si la tiene. */
export function avisoSinEspecialidad(disponibles: TecnicoDisponible[]): string {
  if (disponibles.length === 0) return "No tienes la especialidad de este tipo de equipo y no hay técnicos activos que la tengan.";
  const quienes = enLista(disponibles.map((d) => d.nombre));
  return `No tienes la especialidad de este tipo de equipo. El ingreso debe hacerlo un técnico con esa especialidad: ${quienes}.`;
}

export function TecnicoResponsable({ tipoElegido, disponibles, valor, alCambiar, error }: Props) {
  const yo = disponibles?.find((d) => d.es_usted);

  // El responsable es siempre quien hace el ingreso; sin la especialidad no queda ninguno y no se puede guardar
  useEffect(() => {
    if (!disponibles) return;
    const debe = yo ? String(yo.id) : "";
    if (valor !== debe) alCambiar(debe);
  }, [disponibles, yo, valor, alCambiar]);

  if (tipoElegido && yo) {
    return (
      <Campo etiqueta="Técnico responsable" error={error}>
        <Entrada readOnly value={texto(yo)} />
      </Campo>
    );
  }

  const sinEspecialidad = tipoElegido && disponibles !== undefined;
  return (
    <>
      <Campo etiqueta="Técnico responsable" ayuda={tipoElegido ? undefined : "Elige primero el tipo de equipo"}>
        <Entrada disabled value="" placeholder={sinEspecialidad ? "Sin especialidad para este equipo" : "Elige primero el tipo de equipo"} />
      </Campo>
      {sinEspecialidad && <Alerta tono="peligro">{avisoSinEspecialidad(disponibles)}</Alerta>}
    </>
  );
}
