import { describe, expect, it } from "vitest";

import { cantidad, cuentaRegresiva, deEntradaLocal, dinero, duracion, fecha, fechaHora, iniciales } from "./formato";
import {
  PATRON_PRECIO,
  cedulaValida,
  color,
  contrasena,
  correo,
  identificacion,
  marcaNueva,
  modelo,
  nombreOpcional,
  nombrePersona,
  requisitosContrasena,
  rucValido,
  serie,
  telefono,
  textoOpcional,
  tienePalabras,
} from "./validaciones";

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

describe("validaciones de contenido de los formularios", () => {
  it("el nombre de una persona no admite números ni símbolos", () => {
    const nombre = nombrePersona("el nombre completo", 100, 3);
    expect(nombre.safeParse("547477").success).toBe(false);
    expect(nombre.safeParse("Juan 2 Pérez").success).toBe(false);
    expect(nombre.safeParse("Ana @ Mora").success).toBe(false);
    expect(nombre.safeParse("María José Ñañez-O'Brien").success).toBe(true);
    expect(nombreOpcional().safeParse("").success).toBe(true);
    expect(nombreOpcional().safeParse("Ch4lan").success).toBe(false);
  });

  it("la cédula y el RUC deben tener dígitos válidos", () => {
    expect(cedulaValida("1710034065")).toBe(true);
    expect(cedulaValida("1710034066")).toBe(false);
    expect(cedulaValida("7777777777")).toBe(false);
    expect(rucValido("1710034065001")).toBe(true);
    expect(rucValido("7777777777777")).toBe(false);
    expect(rucValido("1790011674001")).toBe(true);
    expect(identificacion.safeParse("7777777777777").error?.issues[0].message).toBe("El RUC no es válido: revisa los dígitos.");
    expect(identificacion.safeParse("1234567890").error?.issues[0].message).toBe("La cédula no es válida: revisa los dígitos.");
    expect(identificacion.safeParse("").success).toBe(true);
  });

  it("color, modelo, serie y marca solo admiten los caracteres que les corresponden", () => {
    expect(color.safeParse("Negro/Rojo").success).toBe(true);
    expect(color.safeParse("123").success).toBe(false);
    expect(modelo.safeParse("Inspiron 15 (3520)").success).toBe(true);
    expect(modelo.safeParse("<script>").success).toBe(false);
    expect(serie.safeParse("SN-4F7/22").success).toBe(true);
    expect(serie.safeParse("SN@#$").success).toBe(false);
    expect(marcaNueva.safeParse("3M").success).toBe(true);
    expect(marcaNueva.safeParse("1234").success).toBe(false);
  });

  it("los textos descriptivos no pueden ser solo números o símbolos", () => {
    expect(tienePalabras("1111111111")).toBe(false);
    expect(tienePalabras("No enciende")).toBe(true);
    expect(textoOpcional(100).safeParse("").success).toBe(true);
    expect(textoOpcional(100).safeParse("!!!").success).toBe(false);
  });
});
