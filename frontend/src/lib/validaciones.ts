/** Esquemas Zod compartidos por los formularios (mismas reglas que el backend). */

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

export const telefono = z.string().regex(/^09\d{8}$/, "Escribe 10 dígitos que empiecen en 09.");
export const correo = z.string().trim().min(1, "Escribe el correo.").email("Revisa el correo: falta @ o el dominio.");
export const identificacion = z
  .string()
  .regex(/^(\d{10}|\d{13})?$/, "Escribe una cédula de 10 dígitos o un RUC de 13.")
  .optional()
  .or(z.literal(""));

/** Precio con hasta 2 decimales: "10", "10,50" o "10.50". */
export const PATRON_PRECIO = /^\d+([.,]\d{1,2})?$/;
export const MENSAJE_PRECIO = "Usa 10, 10,50 o 30,50";

export function aDecimal(texto: string): string {
  return texto.trim().replace(",", ".");
}

export const nombrePersona = (campo: string) => z.string().trim().min(2, `Escribe ${campo}.`).max(100);
