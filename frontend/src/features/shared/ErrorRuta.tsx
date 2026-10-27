import { useRouteError } from "react-router";

import { EstadoError } from "@/design-system";

/** Error inesperado de una pantalla: mensaje claro con "Reintentar" y "Volver al inicio". */
export default function ErrorRuta() {
  const error = useRouteError();
  return (
    <main className="flex min-h-screen items-center justify-center bg-fondo p-4">
      <EstadoError
        error={error instanceof Error ? { message: "Recarga la página para continuar." } : error}
        alReintentar={() => window.location.reload()}
        accionExtra={
          <a href="/" className="inline-flex h-10 items-center px-4 font-medium text-acento-texto hover:underline">
            Volver al inicio
          </a>
        }
      />
    </main>
  );
}
