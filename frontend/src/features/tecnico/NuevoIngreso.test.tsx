import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { MemoryRouter } from "react-router";
import { afterAll, beforeAll, describe, expect, it } from "vitest";

import { ProveedorAvisos } from "@/design-system";

import NuevoIngreso from "./NuevoIngreso";

const servidor = setupServer(
  http.get("*/api/v1/*", () => HttpResponse.json([])),
);
beforeAll(() => servidor.listen({ onUnhandledRequest: "bypass" }));
afterAll(() => servidor.close());

function pintar() {
  const cliente = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={cliente}>
      <ProveedorAvisos>
        <MemoryRouter>
          <NuevoIngreso />
        </MemoryRouter>
      </ProveedorAvisos>
    </QueryClientProvider>,
  );
}

describe("NuevoIngreso: cédula, RUC y teléfono", () => {
  it("la cédula admite solo números y como máximo 10", async () => {
    pintar();
    const cedula = screen.getByRole("textbox", { name: /^Cédula/ });
    await userEvent.type(cedula, "17a1-0034065x999");
    expect(cedula).toHaveValue("1710034065");
  });

  it("con RUC admite 13 números y al volver a cédula recorta a 10", async () => {
    pintar();
    await userEvent.selectOptions(screen.getByLabelText("Documento"), "RUC");
    const ruc = screen.getByRole("textbox", { name: /^RUC/ });
    await userEvent.type(ruc, "1710034065001777");
    expect(ruc).toHaveValue("1710034065001");
    await userEvent.selectOptions(screen.getByLabelText("Documento"), "CEDULA");
    expect(screen.getByRole("textbox", { name: /^Cédula/ })).toHaveValue("1710034065");
  });

  it("el teléfono no deja escribir letras", async () => {
    pintar();
    const telefono = screen.getByLabelText("Teléfono / WhatsApp");
    await userEvent.type(telefono, "09a9-123 4567");
    expect(telefono).toHaveValue("0991234567");
  });
});
