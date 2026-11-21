/** Tecnico responsable del ingreso: quien lo registra; solo si no tiene la especialidad se elige otro. */

import { useEffect } from "react";

import type { TecnicoDisponible } from "@/api/tipos";
import { Alerta, Campo, Entrada, Selector } from "@/design-system";

type Props = {
  tipoElegido: boolean;
  disponibles: TecnicoDisponible[] | undefined;
  valor: string;
  alCambiar: (valor: string) => void;
  error?: string;
};

const texto = (t: TecnicoDisponible) => `${t.nombre}${t.es_usted ? " (tú)" : ""} · ${t.tickets_activos} activos`;

export function TecnicoResponsable({ tipoElegido, disponibles, valor, alCambiar, error }: Props) {
  const yo = disponibles?.find((d) => d.es_usted);

  // Con la especialidad, el responsable es siempre quien hace el ingreso; sin ella, se descarta una eleccion que ya no vale
  useEffect(() => {
    if (!disponibles) return;
    if (yo) {
      if (valor !== String(yo.id)) alCambiar(String(yo.id));
    } else if (valor && !disponibles.some((d) => String(d.id) === valor)) {
      alCambiar("");
    }
  }, [disponibles, yo, valor, alCambiar]);

  if (tipoElegido && yo) {
    return (
      <Campo etiqueta="Técnico responsable" error={error}>
        <Entrada readOnly value={texto(yo)} />
      </Campo>
    );
  }

  const sinEspecialidad = tipoElegido && disponibles !== undefined && disponibles.length > 0;
  return (
    <>
      <Campo
        etiqueta="Técnico responsable"
        error={error}
        ayuda={!tipoElegido ? "Elige primero el tipo de equipo" : sinEspecialidad ? "No tienes la especialidad de este tipo de equipo. Elige a un técnico que sí la tenga." : undefined}
      >
        <Selector disabled={!tipoElegido} value={valor} onChange={(e) => alCambiar(e.target.value)}>
          <option value="">{tipoElegido ? "Elige un técnico" : "Elige primero el tipo de equipo"}</option>
          {disponibles?.map((d) => (
            <option key={d.id} value={d.id}>
              {texto(d)}
            </option>
          ))}
        </Selector>
      </Campo>
      {tipoElegido && disponibles?.length === 0 && <Alerta tono="advertencia">No hay técnicos activos con esa especialidad.</Alerta>}
    </>
  );
}
