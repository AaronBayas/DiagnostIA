import { SearchX } from "lucide-react";
import { useEffect } from "react";
import { Link } from "react-router";

import { EstadoVacio } from "@/design-system";

export default function NoEncontrada() {
  useEffect(() => {
    document.title = "Página no encontrada · DiagnostIA";
  }, []);
  return (
    <main className="flex min-h-screen items-center justify-center bg-fondo p-4">
      <EstadoVacio
        icono={SearchX}
        titulo="No encontramos esta página"
        descripcion="Revisa la dirección o vuelve al inicio."
        accion={
          <Link to="/" className="inline-flex min-h-11 items-center px-2 font-medium text-acento-texto hover:underline">
            Ir al inicio
          </Link>
        }
      />
    </main>
  );
}
