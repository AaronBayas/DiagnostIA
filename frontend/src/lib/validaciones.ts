/** Esquemas Zod compartidos por los formularios (mismas reglas que backend/app/schemas/comun.py). */

import { z } from "zod";

export const MENSAJE_POLITICA = "Usa al menos 8 caracteres, una letra y un número.";

export const contrasena = z
  .string()
  .min(8, MENSAJE_POLITICA)
  .regex(/[A-Za-zÁÉÍÓÚáéíóúÑñ]/, MENSAJE_POLITICA)
  .regex(/\d/, MENSAJE_POLITICA);

export const requisitosContrasena = (valor: string) => [
  { texto: "Al menos 8 caracteres", cumple: valor.length >= 8 },
  { texto: "Al menos una letra", cumple: /[A-Za-zÁÉÍÓÚáéíóúÑñ]/.test(valor) },
  { texto: "Al menos un número", cumple: /\d/.test(valor) },
];

const LETRAS = "A-Za-zÁÉÍÓÚÜÑáéíóúüñ";
export const contarLetras = (valor: string) => valor.match(new RegExp(`[${LETRAS}]`, "g"))?.length ?? 0;
const limpio = (valor: string) => valor.replace(/\s+/g, " ").trim();

export const MENSAJE_NOMBRE = "Usa solo letras en el nombre, sin números ni símbolos.";
export const MENSAJE_DESCRIBIR = "Describe con palabras; no escribas solo números o símbolos.";
const SOLO_NOMBRE = new RegExp(`^[${LETRAS} .'&-]+$`);
const esNombre = (v: string) => SOLO_NOMBRE.test(v) && contarLetras(v) >= 2;

/** Texto libre que debe describir algo: con al menos `letras` letras, no solo numeros o simbolos. */
export const tienePalabras = (valor: string, letras = 3) => contarLetras(valor) >= letras;

export const telefono = z.string().regex(/^09\d{8}$/, "Escribe 10 dígitos que empiecen en 09.");
export const correo = z.string().trim().min(1, "Escribe el correo.").email("Revisa el correo: falta @ o el dominio.");

/** Cedula ecuatoriana: provincia 01-24 o 30, tercer digito menor a 6 y digito verificador modulo 10. */
export function cedulaValida(numero: string): boolean {
  if (!/^\d{10}$/.test(numero)) return false;
  const provincia = Number(numero.slice(0, 2));
  if (!((provincia >= 1 && provincia <= 24) || provincia === 30) || Number(numero[2]) >= 6) return false;
  const suma = [...numero.slice(0, 9)].reduce((s, d, i) => {
    const p = Number(d) * (i % 2 === 0 ? 2 : 1);
    return s + (p > 9 ? p - 9 : p);
  }, 0);
  return (10 - (suma % 10)) % 10 === Number(numero[9]);
}

/** RUC: persona natural (cedula + establecimiento), entidad publica (6) o sociedad (9; solo estructura). */
export function rucValido(numero: string): boolean {
  if (!/^\d{13}$/.test(numero)) return false;
  const provincia = Number(numero.slice(0, 2));
  if (!((provincia >= 1 && provincia <= 24) || provincia === 30)) return false;
  const tercero = Number(numero[2]);
  if (tercero < 6) return cedulaValida(numero.slice(0, 10)) && numero.slice(10) !== "000";
  if (tercero === 6) return numero.slice(9) !== "0000";
  return tercero === 9 && numero.slice(10) !== "000";
}

export const identificacion = z
  .string()
  .regex(/^(\d{10}|\d{13})?$/, "Escribe una cédula de 10 dígitos o un RUC de 13.")
  .refine((v) => !v || (v.length === 10 ? cedulaValida(v) : rucValido(v)), (v) => ({
    message: `${v?.length === 10 ? "La cédula no es válida" : "El RUC no es válido"}: revisa los dígitos.`,
  }))
  .optional()
  .or(z.literal(""));

/** Precio con hasta 2 decimales: "10", "10,50" o "10.50". */
export const PATRON_PRECIO = /^\d+([.,]\d{1,2})?$/;
export const MENSAJE_PRECIO = "Usa 10, 10,50 o 30,50";

export function aDecimal(texto: string): string {
  return texto.trim().replace(",", ".");
}

export const nombrePersona = (campo: string, max = 100, min = 2) =>
  z.string().trim().min(min, `Escribe ${campo}.`).max(max).refine((v) => esNombre(limpio(v)), MENSAJE_NOMBRE);

export const nombreOpcional = (max = 60) =>
  z.string().trim().max(max).refine((v) => !v || esNombre(limpio(v)), MENSAJE_NOMBRE);

/** Campo opcional que, si se llena, debe cumplir `valido`. */
const opcional = (max: number, valido: (v: string) => boolean, mensaje: string) =>
  z.string().trim().max(max).refine((v) => !v || valido(v), mensaje);

export const color = opcional(40, (v) => new RegExp(`^[${LETRAS} /-]+$`).test(v) && contarLetras(v) >= 3, "Escribe el color solo con letras.");
export const modelo = opcional(120, (v) => new RegExp(`^[${LETRAS}0-9 .,/()+#_-]+$`).test(v), "El modelo admite letras, números, espacios y . , / ( ) + # _ -");
export const serie = opcional(100, (v) => /^[A-Za-z0-9 ./-]+$/.test(v), "El número de serie admite letras, números, espacios y . / -");
export const marcaNueva = opcional(80, (v) => new RegExp(`^[${LETRAS}0-9 .'&+-]+$`).test(v) && contarLetras(v) >= 1, "Escribe la marca con letras y números, sin otros símbolos.");
export const textoOpcional = (max: number) => opcional(max, (v) => tienePalabras(v, 2), MENSAJE_DESCRIBIR);
