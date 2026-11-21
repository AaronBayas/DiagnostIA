import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { http, HttpResponse } from "msw";
import { setupServer } from "msw/node";
import { afterAll, afterEach, beforeAll, describe, expect, it } from "vitest";

import type { FilaRendimiento, Rendimiento } from "@/api/tipos";

import { RendimientoTecnicos, moverPeriodo } from "./RendimientoTecnicos";

const fila = (id: number, nombre: string, asignados: number, atrasados: number): FilaRendimiento => ({
  id,
  nombre,
  foto_url: null,
  asignados,
  finalizados: asignados - 1,
  activos: atrasados + 1,
  atrasados,
  cancelados: 0,
  porcentaje_a_tiempo: 75,
  promedio_segundos: 2 * 86400,
});

const AARON = fila(5, "Aaron Bayas", 8, 2);
const JOSTIN = fila(28, "Jostin Fernando Chalan", 4, 0);

function respuesta(tecnico: string | null): Rendimiento {
  const filas = tecnico === "5" ? [AARON] : [AARON, JOSTIN];
  return {
    periodo: "semana",
    desde: "2026-11-16T05:00:00Z",
    hasta: "2026-11-23T05:00:00Z",
    tecnicos_disponibles: [
      { id: 5, nombre: "Aaron Bayas" },
      { id: 28, nombre: "Jostin Fernando Chalan" },
    ],
    total: { ...fila(0, "Todos", filas.reduce((s, f) => s + f.asignados, 0), 2) },
    variacion_asignados: 3,
    filas,
  };
}

const pedidos: URL[] = [];
const servidor = setupServer(
  http.get("*/api/v1/admin/rendimiento", ({ request }) => {
    const url = new URL(request.url);
    pedidos.push(url);
    return HttpResponse.json(respuesta(url.searchParams.get("tecnico_id")));
  }),
);

beforeAll(() => servidor.listen({ onUnhandledRequest: "error" }));
afterEach(() => {
  servidor.resetHandlers();
  pedidos.length = 0;
});
afterAll(() => servidor.close());

function mostrar() {
  const cliente = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={cliente}>
      <RendimientoTecnicos />
    </QueryClientProvider>,
  );
}

describe("RendimientoTecnicos", () => {
  it("muestra una fila y tres barras por técnico", async () => {
    mostrar();
    const grafica = await screen.findByRole("list", { name: "Gráfica de rendimiento por técnico" });
    const filas = within(grafica).getAllByRole("listitem");
    expect(filas).toHaveLength(2);
    expect(within(filas[0]).getByText("Aaron Bayas")).toBeInTheDocument();
    expect(within(filas[0]).getByText("Asignados: 8")).toBeInTheDocument();
    expect(within(filas[0]).getByText("Finalizados: 7")).toBeInTheDocument();
    expect(within(filas[0]).getByText("Atrasados: 2")).toBeInTheDocument();
    expect(screen.getAllByText("Jostin Fernando Chalan").length).toBeGreaterThanOrEqual(2);
    expect(screen.getByText("+3 frente al período anterior")).toBeInTheDocument();
    expect(screen.queryByText("Entregados a tiempo")).not.toBeInTheDocument();
    expect(screen.queryByText("Tiempo prom. reparación")).not.toBeInTheDocument();
    expect(screen.queryByRole("columnheader", { name: "A tiempo" })).not.toBeInTheDocument();
    expect(screen.queryByRole("columnheader", { name: "Tiempo prom." })).not.toBeInTheDocument();
    expect(screen.getAllByRole("columnheader", { name: "Cancelados" }).length).toBeGreaterThan(0);
  });

  it("en celular no repite una tabla: activos y cancelados van bajo el nombre en la gráfica", async () => {
    mostrar();
    const grafica = await screen.findByRole("list", { name: "Gráfica de rendimiento por técnico" });
    const [aaron, jostin] = within(grafica).getAllByRole("listitem");
    expect(within(aaron).getByText("3 activos · 0 cancelados")).toBeInTheDocument();
    expect(within(jostin).getByText("1 activo · 0 cancelados")).toBeInTheDocument();
    expect(screen.queryByRole("table", { name: "Resumen por técnico" })).not.toBeInTheDocument();
  });

  it("al elegir un técnico pide y muestra solo sus datos", async () => {
    mostrar();
    await screen.findByRole("list", { name: "Gráfica de rendimiento por técnico" });
    await userEvent.click(screen.getByRole("combobox", { name: "Técnico" }));
    const lista = screen.getByRole("listbox");
    expect(within(lista).getAllByRole("option").map((o) => o.textContent)).toEqual(["Todos los técnicos", "Aaron Bayas", "Jostin Fernando Chalan"]);
    expect(lista.className).toContain("max-h-60");
    await userEvent.click(within(lista).getByRole("option", { name: "Aaron Bayas" }));
    const grafica = screen.getByRole("list", { name: "Gráfica de rendimiento por técnico" });
    await within(grafica).findByText("Aaron Bayas");
    await expect.poll(() => within(grafica).queryAllByRole("listitem").length).toBe(1);
    expect(pedidos.at(-1)?.searchParams.get("tecnico_id")).toBe("5");
    expect(pedidos.at(-1)?.searchParams.get("periodo")).toBe("semana");
  });

  it("sin movimiento en el período muestra el aviso en vez de barras en cero", async () => {
    const quieto = { ...fila(5, "Aaron Bayas", 0, 0), finalizados: 0, activos: 2 };
    servidor.use(
      http.get("*/api/v1/admin/rendimiento", () => HttpResponse.json({ ...respuesta(null), filas: [quieto], total: { ...quieto, id: 0 } })),
    );
    mostrar();
    expect(await screen.findByText("Sin tickets en este período")).toBeInTheDocument();
    expect(screen.queryByRole("list", { name: "Gráfica de rendimiento por técnico" })).not.toBeInTheDocument();
  });

  it("la semana que cruza de mes o de año muestra ambas fechas completas", async () => {
    servidor.use(
      http.get("*/api/v1/admin/rendimiento", () =>
        HttpResponse.json({ ...respuesta(null), desde: "2026-11-30T05:00:00Z", hasta: "2026-12-07T05:00:00Z" }),
      ),
    );
    const { unmount } = mostrar();
    expect(await screen.findByText("30 nov – 6 dic 2026")).toBeInTheDocument();
    unmount();
    servidor.use(
      http.get("*/api/v1/admin/rendimiento", () =>
        HttpResponse.json({ ...respuesta(null), desde: "2026-12-28T05:00:00Z", hasta: "2027-01-04T05:00:00Z" }),
      ),
    );
    mostrar();
    expect(await screen.findByText("28 dic 2026 – 3 ene 2027")).toBeInTheDocument();
  });

  it("el selector de técnico no deja escribir y se vuelve a abrir en cada clic", async () => {
    mostrar();
    await screen.findByRole("list", { name: "Gráfica de rendimiento por técnico" });
    const selector = screen.getByRole("combobox", { name: "Técnico" });
    expect(selector.tagName).toBe("BUTTON");
    expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
    await userEvent.click(selector);
    await userEvent.click(within(screen.getByRole("listbox")).getByRole("option", { name: "Aaron Bayas" }));
    expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
    expect(selector).toHaveTextContent("Aaron Bayas");
    await userEvent.click(selector);
    await userEvent.click(within(screen.getByRole("listbox")).getByRole("option", { name: "Jostin Fernando Chalan" }));
    expect(selector).toHaveTextContent("Jostin Fernando Chalan");
    await expect.poll(() => pedidos.at(-1)?.searchParams.get("tecnico_id")).toBe("28");
    await userEvent.click(selector);
    expect(screen.getByRole("listbox")).toBeInTheDocument();
    await userEvent.keyboard("{Escape}");
    expect(screen.queryByRole("listbox")).not.toBeInTheDocument();
  });

  it("cambia de período con Día, Semana y Mes", async () => {
    mostrar();
    await screen.findByRole("list", { name: "Gráfica de rendimiento por técnico" });
    await userEvent.click(screen.getByRole("button", { name: "Mes" }));
    await expect.poll(() => pedidos.at(-1)?.searchParams.get("periodo")).toBe("mes");
    expect(screen.getByRole("button", { name: "Mes" })).toHaveAttribute("aria-pressed", "true");
  });
});

describe("moverPeriodo", () => {
  it("avanza y retrocede según el período", () => {
    expect(moverPeriodo("semana", "2026-11-20", -1)).toBe("2026-11-13");
    expect(moverPeriodo("mes", "2026-11-20", 1)).toBe("2026-12-20");
    expect(moverPeriodo("mes", "2026-03-31", -1)).toBe("2026-02-28");
    expect(moverPeriodo("dia", "2026-11-01", -1)).toBe("2026-10-31");
  });
});
