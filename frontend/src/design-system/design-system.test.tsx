import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { Trash2 } from "lucide-react";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";

import { Boton, BotonIcono } from "./Boton";
import { Campo, Entrada, Interruptor, SelectorBuscable } from "./Campos";
import { DialogoConfirmar } from "./Dialogos";
import { InsigniaEstado } from "./Insignias";

describe("Boton", () => {
  it("muestra el estado de carga y se desactiva", () => {
    render(<Boton cargando>Guardar</Boton>);
    const boton = screen.getByRole("button", { name: "Guardar" });
    expect(boton).toBeDisabled();
    expect(boton).toHaveAttribute("aria-busy", "true");
  });

  it("el boton con icono exige etiqueta accesible", () => {
    render(<BotonIcono icono={Trash2} etiqueta="Quitar línea" />);
    expect(screen.getByRole("button", { name: "Quitar línea" })).toBeInTheDocument();
  });
});

describe("Campo", () => {
  it("enlaza la etiqueta y anuncia el error", () => {
    render(
      <Campo etiqueta="Correo" error="Revisa el correo">
        <Entrada />
      </Campo>,
    );
    const entrada = screen.getByLabelText("Correo");
    expect(entrada).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByRole("alert")).toHaveTextContent("Revisa el correo");
    expect(entrada.getAttribute("aria-describedby")).toBeTruthy();
  });
});

describe("Interruptor", () => {
  it("expone role switch y cambia con clic", async () => {
    const alCambiar = vi.fn();
    render(<Interruptor activo={false} alCambiar={alCambiar} etiqueta="Activar técnico" />);
    await userEvent.click(screen.getByRole("switch", { name: "Activar técnico" }));
    expect(alCambiar).toHaveBeenCalledWith(true);
  });
});

describe("SelectorBuscable", () => {
  function Prueba() {
    const [valor, setValor] = useState("");
    return (
      <SelectorBuscable
        id="marca"
        valor={valor}
        alCambiar={setValor}
        opciones={[
          { valor: "1", texto: "Lenovo" },
          { valor: "2", texto: "HP" },
        ]}
      />
    );
  }

  it("filtra y elige con el teclado", async () => {
    render(<Prueba />);
    const combo = screen.getByRole("combobox");
    await userEvent.type(combo, "len");
    expect(screen.getAllByRole("option")).toHaveLength(1);
    await userEvent.keyboard("{Enter}");
    expect(combo).toHaveValue("Lenovo");
  });
});

describe("DialogoConfirmar", () => {
  it("es un dialogo modal con titulo y cierra con Escape", async () => {
    const alCerrar = vi.fn();
    render(
      <DialogoConfirmar abierto alCerrar={alCerrar} alConfirmar={() => undefined} titulo="¿Rechazar la orden?" textoConfirmar="Sí, rechazar">
        Se cancela la reparación.
      </DialogoConfirmar>,
    );
    const dialogo = screen.getByRole("dialog", { name: "¿Rechazar la orden?" });
    expect(dialogo).toHaveAttribute("aria-modal", "true");
    expect(screen.getByRole("button", { name: "Sí, rechazar" })).toHaveFocus();
    await userEvent.keyboard("{Escape}");
    expect(alCerrar).toHaveBeenCalled();
  });
});

describe("InsigniaEstado", () => {
  it("usa el nombre legible del estado", () => {
    render(<InsigniaEstado estado="EN_REPARACION" />);
    expect(screen.getByText("En reparación")).toBeInTheDocument();
  });
});
