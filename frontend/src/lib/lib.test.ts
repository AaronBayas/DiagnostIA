import { describe, expect, it } from "vitest";

import { cantidad, cuentaRegresiva, deEntradaLocal, dinero, duracion, fecha, fechaHora, iniciales } from "./formato";
import { PATRON_PRECIO, contrasena, correo, requisitosContrasena, telefono } from "./validaciones";

describe("formato (RNF-18)", () => {
  it("formatea dinero con punto de miles y coma decimal", () => {
    expect(dinero("1234.5")).toBe("$1.234,50");
    expect(dinero(10)).toBe("$10,00");
    expect(dinero("0")).toBe("$0,00");
  });

  it("formatea fechas en America/Guayaquil", () => {
    expect(fechaHora("2026-06-14T14:24:00Z")).toBe("14 jun 2026 · 09:24");
    expect(fecha("2026-06-14T03:00:00Z")).toBe("13 jun 2026");
    expect(fechaHora(null)).toBe("");
  });

  it("convierte la entrada local a UTC", () => {
    expect(deEntradaLocal("2026-06-15T17:00")).toBe("2026-06-15T22:00:00.000Z");
  });

  it("duraciones y cuenta regresiva", () => {
    expect(duracion(8 * 3600)).toBe("8 h");
    expect(duracion(1.8 * 86400)).toBe("1,8 días");
    expect(duracion(null)).toBe("Sin datos");
    expect(cuentaRegresiva(85_270)).toBe("23:41:10");
    expect(cuentaRegresiva(65)).toBe("01:05");
    expect(cantidad("1.5")).toBe("1,5");
    expect(iniciales("Mateo Ruiz Paredes")).toBe("MR");
  });
});

describe("validaciones", () => {
  it("telefono de 10 digitos que empieza en 09", () => {
    expect(telefono.safeParse("0987654321").success).toBe(true);
    expect(telefono.safeParse("0887654321").success).toBe(false);
    expect(telefono.safeParse("098765432").success).toBe(false);
  });

  it("correo valido", () => {
    expect(correo.safeParse("cliente@correo.ec").success).toBe(true);
    expect(correo.safeParse("cliente@").success).toBe(false);
  });

  it("politica de contrasena (RNF-01)", () => {
    expect(contrasena.safeParse("Taller2026").success).toBe(true);
    expect(contrasena.safeParse("sololetras").success).toBe(false);
    expect(contrasena.safeParse("1234567").success).toBe(false);
    expect(requisitosContrasena("abc1").map((r) => r.cumple)).toEqual([false, true, true]);
  });

  it("precio acepta 10, 10,50 o 10.50 con hasta dos decimales", () => {
    for (const v of ["10", "10,50", "10.5", "0"]) expect(PATRON_PRECIO.test(v)).toBe(true);
    for (const v of ["10,505", "abc", "-1", "1.2.3"]) expect(PATRON_PRECIO.test(v)).toBe(false);
  });
});
