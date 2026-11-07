import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { DetalleIA } from "@/api/tipos";

import { DetalleAnalisis } from "./AnalisisIA";

const paso = (fase: DetalleIA["pasos"][number]["fase"], titulo: string, verificacion = "") => ({
  fase,
  titulo,
  detalle: `Detalle de ${titulo.toLowerCase()}`,
  herramientas: ["Destornillador Phillips #0"],
  precaucion: "",
  verificacion,
});

const DETALLE: DetalleIA = {
  diagnostico_general: "Probable daño por líquido en la placa base.",
  coincidencia_con_reporte: "PARCIAL",
  observaciones_imagenes: [
    { foto: "Vista general", observacion: "Manchas secas en el teclado", relacion: "CONFIRMA" },
    { foto: "Otra zona afectada", observacion: "Puerto de carga limpio", relacion: "NO_CONCLUYENTE" },
  ],
  causas_probables: [
    { causa: "Cortocircuito por líquido", probabilidad: "ALTA", evidencia: "Síntomas y foto 1" },
  ],
  dificultad: "MEDIA",
  herramientas: ["Multímetro"],
  repuestos_posibles: [],
  advertencias: ["Desconecta la batería antes de abrir el equipo."],
  pasos: [
    paso("COMPROBACION", "Desconectar la batería"),
    paso("REPARACION", "Limpiar la placa"),
    paso("PRUEBA_FINAL", "Encender el equipo", "Enciende y carga"),
  ],
  limitaciones: "Hay que abrir el equipo para confirmar.",
};

describe("DetalleAnalisis", () => {
  it("muestra el diagnóstico general, la evidencia por foto y los pasos numerados por fase", () => {
    render(<DetalleAnalisis detalle={DETALLE} danio="Daño por líquido en la placa base" />);
    expect(screen.getByText("Probable daño por líquido en la placa base.")).toBeInTheDocument();
    expect(screen.getByText("Coincide en parte con el daño reportado")).toBeInTheDocument();
    expect(screen.getByText("Manchas secas en el teclado")).toBeInTheDocument();
    expect(screen.getByText("Probabilidad alta")).toBeInTheDocument();
    expect(screen.getByText("Desconecta la batería antes de abrir el equipo.")).toBeInTheDocument();

    const pasos = screen.getAllByText(/^Paso \d+:/).map((n) => n.parentElement?.textContent);
    expect(pasos).toEqual([
      "Paso 1: Desconectar la batería",
      "Paso 2: Limpiar la placa",
      "Paso 3: Encender el equipo",
    ]);
    const final = screen.getByText("Prueba final").parentElement as HTMLElement;
    expect(within(final).getByText("Enciende y carga")).toBeInTheDocument();
    expect(screen.queryByText("Repuestos posibles")).not.toBeInTheDocument();
  });
});
