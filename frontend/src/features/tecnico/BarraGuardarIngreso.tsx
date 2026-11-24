/** Barra fija del nuevo ingreso (v1.8): el cliente acepta los terminos en el local y el ingreso se guarda de una vez. */

import { Save } from "lucide-react";
import { useState } from "react";

import type { IngresoPresencial } from "@/api/tipos";
import { Alerta, Boton, Casilla } from "@/design-system";

const FALTA_ACEPTAR = "Marca que el cliente aceptó los términos y condiciones en el local.";

/** Texto del aviso que confirma (o no) el envio de la copia al correo del cliente. */
export function avisoCorreo(salida: IngresoPresencial): { texto: string; tono: "exito" | "peligro" } {
  if (salida.envio_estado === "FALLIDO") {
    return { texto: `Ingreso guardado, pero no pudimos enviar el correo a ${salida.correo}. Revisa el correo del cliente.`, tono: "peligro" };
  }
  return { texto: `Ingreso guardado. Enviamos al correo del cliente (${salida.correo}) los datos registrados en el formulario.`, tono: "exito" };
}

type Props = { cargando: boolean; error?: string; alCancelar: () => void; alGuardar: () => void };

export function BarraGuardarIngreso({ cargando, error, alCancelar, alGuardar }: Props) {
  const [aceptado, setAceptado] = useState(false);
  const [falta, setFalta] = useState(false);
  return (
    <div className="mx-auto flex max-w-[1400px] flex-col gap-3 px-4 py-3 sm:flex-row sm:items-center sm:justify-between sm:px-6">
      <div className="flex flex-col gap-1">
        <Casilla
          etiqueta="El cliente aceptó los términos y condiciones en el local"
          descripcion="Al guardar, el cliente recibe una copia del ingreso y de los términos."
          checked={aceptado}
          aria-invalid={falta || undefined}
          onChange={(e) => {
            setAceptado(e.target.checked);
            if (e.target.checked) setFalta(false);
          }}
        />
        {falta && (
          <p role="alert" className="text-sm text-peligro">
            {FALTA_ACEPTAR}
          </p>
        )}
      </div>
      {error && <Alerta tono="peligro">{error}</Alerta>}
      <div className="grid grid-cols-2 gap-2 sm:flex sm:shrink-0">
        <Boton variante="secundario" onClick={alCancelar}>
          Cancelar
        </Boton>
        <Boton icono={Save} cargando={cargando} onClick={() => (aceptado ? alGuardar() : setFalta(true))}>
          Guardar ingreso
        </Boton>
      </div>
    </div>
  );
}
