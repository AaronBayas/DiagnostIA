import { render, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { TecnicoDisponible } from "@/api/tipos";

import { TecnicoResponsable } from "./TecnicoResponsable";

const YO: TecnicoDisponible = { id: 5, nombre: "Aaron Bayas", tickets_activos: 3, es_usted: true };
const JOSTIN: TecnicoDisponible = { id: 28, nombre: "Jostin Chalan", tickets_activos: 1, es_usted: false };
const ANDERSON: TecnicoDisponible = { id: 29, nombre: "Anderson Chalan", tickets_activos: 0, es_usted: false };

describe("TecnicoResponsable", () => {
  it("con la especialidad muestra solo al técnico que hace el ingreso, sin poder cambiarlo", () => {
    const alCambiar = vi.fn();
    render(<TecnicoResponsable tipoElegido disponibles={[YO, JOSTIN]} valor="" alCambiar={alCambiar} />);
    const campo = screen.getByLabelText("Técnico responsable");
    expect(campo).toHaveValue("Aaron Bayas (tú) · 3 activos");
    expect(campo).toHaveAttribute("readonly");
    expect(screen.queryByRole("combobox")).not.toBeInTheDocument();
    expect(screen.queryByText(/Jostin Chalan/)).not.toBeInTheDocument();
    expect(alCambiar).toHaveBeenCalledWith("5");
  });

  it("con la especialidad reemplaza a otro técnico elegido antes por el que hace el ingreso", () => {
    const alCambiar = vi.fn();
    render(<TecnicoResponsable tipoElegido disponibles={[YO, JOSTIN]} valor="28" alCambiar={alCambiar} />);
    expect(alCambiar).toHaveBeenCalledWith("5");
  });

  it("sin la especialidad avisa y deja elegir entre los técnicos que sí la tienen", () => {
    const alCambiar = vi.fn();
    render(<TecnicoResponsable tipoElegido disponibles={[JOSTIN, ANDERSON]} valor="5" alCambiar={alCambiar} />);
    expect(screen.getByText(/No tienes la especialidad de este tipo de equipo/)).toBeInTheDocument();
    const lista = screen.getByRole("combobox", { name: "Técnico responsable" });
    expect(within(lista).getAllByRole("option").map((o) => o.textContent)).toEqual([
      "Elige un técnico",
      "Jostin Chalan · 1 activos",
      "Anderson Chalan · 0 activos",
    ]);
    expect(alCambiar).toHaveBeenCalledWith("");
  });

  it("sin técnicos con la especialidad muestra la advertencia", () => {
    render(<TecnicoResponsable tipoElegido disponibles={[]} valor="" alCambiar={vi.fn()} />);
    expect(screen.getByText("No hay técnicos activos con esa especialidad.")).toBeInTheDocument();
  });

  it("sin tipo de equipo pide elegirlo primero", () => {
    render(<TecnicoResponsable tipoElegido={false} disponibles={undefined} valor="" alCambiar={vi.fn()} />);
    expect(screen.getByRole("combobox", { name: "Técnico responsable" })).toBeDisabled();
  });
});
