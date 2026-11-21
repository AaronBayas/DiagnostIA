import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";

import { BarraGuardarIngreso, avisoCorreo } from "./BarraGuardarIngreso";

describe("BarraGuardarIngreso", () => {
  it("Guardar ingreso está activo y ya no existe Confirmar por el cliente", () => {
    render(<BarraGuardarIngreso cargando={false} alCancelar={vi.fn()} alGuardar={vi.fn()} />);
    expect(screen.getByRole("button", { name: "Guardar ingreso" })).toBeEnabled();
    expect(screen.queryByRole("button", { name: /Confirmar/ })).not.toBeInTheDocument();
  });

  it("no guarda si no se marcó que el cliente aceptó los términos en el local", async () => {
    const alGuardar = vi.fn();
    render(<BarraGuardarIngreso cargando={false} alCancelar={vi.fn()} alGuardar={alGuardar} />);
    await userEvent.click(screen.getByRole("button", { name: "Guardar ingreso" }));
    expect(alGuardar).not.toHaveBeenCalled();
    expect(screen.getByText("Marca que el cliente aceptó los términos y condiciones en el local.")).toBeInTheDocument();
  });

  it("con la casilla marcada guarda el ingreso", async () => {
    const alGuardar = vi.fn();
    render(<BarraGuardarIngreso cargando={false} alCancelar={vi.fn()} alGuardar={alGuardar} />);
    await userEvent.click(screen.getByRole("checkbox", { name: /El cliente aceptó los términos y condiciones en el local/ }));
    await userEvent.click(screen.getByRole("button", { name: "Guardar ingreso" }));
    expect(alGuardar).toHaveBeenCalledOnce();
    expect(screen.queryByText("Marca que el cliente aceptó los términos y condiciones en el local.")).not.toBeInTheDocument();
  });
});

describe("avisoCorreo", () => {
  it("confirma el envío al correo del cliente", () => {
    expect(avisoCorreo({ codigo: "K7M2Q9", correo: "maria@correo.ec", envio_estado: "ENVIADO" })).toEqual({
      texto: "Ingreso guardado. Enviamos al correo del cliente (maria@correo.ec) los datos registrados en el formulario.",
      tono: "exito",
    });
  });

  it("avisa si el correo no se pudo enviar", () => {
    expect(avisoCorreo({ codigo: "K7M2Q9", correo: "maria@correo.ec", envio_estado: "FALLIDO" })).toEqual({
      texto: "Ingreso guardado, pero no pudimos enviar el correo a maria@correo.ec. Revisa el correo del cliente.",
      tono: "peligro",
    });
  });
});
