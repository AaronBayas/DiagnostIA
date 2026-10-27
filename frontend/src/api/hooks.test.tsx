import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { renderHook, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import type { ReactNode } from "react";
import { afterAll, afterEach, beforeAll, describe, expect, it } from "vitest";

import { ErrorApi } from "./cliente";
import { useConsultar, useUsuarioActual } from "./hooks";

const servidor = setupServer(
  http.get("*/api/v1/auth/me", () => HttpResponse.json({ error: { codigo: "SESION_EXPIRADA", mensaje: "Tu sesión terminó." } }, { status: 401 })),
  http.post("*/api/v1/auth/refresh", () => HttpResponse.json({}, { status: 401 })),
  http.post("*/api/v1/publico/consultas", async ({ request }) => {
    expect(request.headers.get("X-Requested-With")).toBe("DiagnostIA");
    return HttpResponse.json(
      { error: { codigo: "CONSULTA_INVALIDA", mensaje: "No encontramos una reparación con esos datos.", campo: null, intento: 2, maximo: 5 } },
      { status: 401 },
    );
  }),
);

beforeAll(() => servidor.listen({ onUnhandledRequest: "error" }));
afterEach(() => servidor.resetHandlers());
afterAll(() => servidor.close());

function envoltorio() {
  const cliente = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return ({ children }: { children: ReactNode }) => <QueryClientProvider client={cliente}>{children}</QueryClientProvider>;
}

describe("hooks de datos", () => {
  it("sin sesion, el usuario actual termina en error 401 tras intentar renovar", async () => {
    const { result } = renderHook(() => useUsuarioActual(), { wrapper: envoltorio() });
    await waitFor(() => expect(result.current.isError).toBe(true));
    expect((result.current.error as ErrorApi).estado).toBe(401);
  });

  it("la consulta publica expone el numero de intento del error generico", async () => {
    const { result } = renderHook(() => useConsultar(), { wrapper: envoltorio() });
    result.current.mutate({ codigo: "K7M2Q9", ultimos4: "0000" });
    await waitFor(() => expect(result.current.isError).toBe(true));
    const error = result.current.error as ErrorApi;
    expect(error.codigo).toBe("CONSULTA_INVALIDA");
    expect(error.extra.intento).toBe(2);
  });
});
