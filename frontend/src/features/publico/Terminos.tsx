import { ArrowLeft } from "lucide-react";
import { useNavigate } from "react-router";

import { useTerminos } from "@/api/hooks";
import { Boton, Cargando, EstadoError, Panel } from "@/design-system";
import { fecha } from "@/lib/formato";

import { PublicoLayout } from "./PublicoLayout";

export default function Terminos() {
  const terminos = useTerminos();
  const navegar = useNavigate();
  const lineas = terminos.data?.contenido.split("\n").filter((l) => l.trim()) ?? [];
  const [titulo, ...clausulas] = lineas;
  return (
    <PublicoLayout titulo="Términos y condiciones">
      <div className="mx-auto max-w-3xl">
        <Boton variante="texto" icono={ArrowLeft} onClick={() => (window.history.length > 1 ? navegar(-1) : navegar("/seguimiento"))}>
          Volver
        </Boton>
        {terminos.isLoading && <Cargando />}
        {terminos.error && <EstadoError error={terminos.error} alReintentar={() => void terminos.refetch()} />}
        {terminos.data && (
          <Panel className="mt-3" titulo={titulo?.toLowerCase().replace(/^./, (c) => c.toUpperCase()) ?? "Términos y condiciones"} subtitulo={`Versión ${terminos.data.version} · vigente desde el ${fecha(terminos.data.fecha_vigencia)}`}>
            <ol className="flex flex-col gap-3 text-base">
              {clausulas.map((c) => (
                <li key={c} className="leading-relaxed">
                  {c}
                </li>
              ))}
            </ol>
          </Panel>
        )}
      </div>
    </PublicoLayout>
  );
}
