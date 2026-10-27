/** Formatos de Ecuador (RNF-18): $1.234,50 y "14 jun 2026 · 09:24" en America/Guayaquil. */

import { formatDistanceToNowStrict } from "date-fns";
import { es } from "date-fns/locale";

const ZONA = "America/Guayaquil";
const MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"];

function partes(fecha: Date): Record<string, string> {
  const formato = new Intl.DateTimeFormat("es-EC", {
    timeZone: ZONA,
    year: "numeric",
    month: "numeric",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    hourCycle: "h23",
  });
  return Object.fromEntries(formato.formatToParts(fecha).map((p) => [p.type, p.value]));
}

export function fechaHora(valor: string | Date | null | undefined): string {
  if (!valor) return "";
  const p = partes(new Date(valor));
  return `${Number(p.day)} ${MESES[Number(p.month) - 1]} ${p.year} · ${p.hour}:${p.minute}`;
}

export function fecha(valor: string | Date | null | undefined): string {
  if (!valor) return "";
  const p = partes(new Date(valor));
  return `${Number(p.day)} ${MESES[Number(p.month) - 1]} ${p.year}`;
}

export function horaLocal(valor: string | Date): number {
  return Number(partes(new Date(valor)).hour);
}

export function hace(valor: string | Date): string {
  return formatDistanceToNowStrict(new Date(valor), { locale: es, addSuffix: true });
}

export function dinero(valor: string | number | null | undefined): string {
  const numero = typeof valor === "string" ? Number(valor) : (valor ?? 0);
  const [entero, decimales] = Math.abs(numero).toFixed(2).split(".");
  const conMiles = entero.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  return `${numero < 0 ? "-" : ""}$${conMiles},${decimales}`;
}

export function cantidad(valor: string | number): string {
  return String(valor).replace(".", ",");
}

/** Duracion legible para los indicadores: "8 h", "1,8 días", "35 min". */
export function duracion(segundos: number | null | undefined): string {
  if (segundos == null) return "Sin datos";
  const horas = segundos / 3600;
  if (horas < 1) return `${Math.max(1, Math.round(segundos / 60))} min`;
  if (horas < 24) return `${Math.round(horas)} h`;
  return `${(horas / 24).toFixed(1).replace(".", ",")} días`;
}

export function cuentaRegresiva(segundos: number): string {
  const total = Math.max(0, Math.floor(segundos));
  const h = Math.floor(total / 3600);
  const m = Math.floor((total % 3600) / 60);
  const s = total % 60;
  const dos = (n: number) => String(n).padStart(2, "0");
  return h > 0 ? `${dos(h)}:${dos(m)}:${dos(s)}` : `${dos(m)}:${dos(s)}`;
}

export function iniciales(nombre: string): string {
  return nombre
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase())
    .join("");
}

/** Valor para <input type="datetime-local"> en hora de Guayaquil. */
export function aEntradaLocal(valor: string | null | undefined): string {
  if (!valor) return "";
  const p = partes(new Date(valor));
  const dos = (n: string) => n.padStart(2, "0");
  return `${p.year}-${dos(p.month)}-${dos(p.day)}T${p.hour}:${p.minute}`;
}

/** Interpreta un datetime-local como hora de Guayaquil (UTC-5, sin horario de verano). */
export function deEntradaLocal(valor: string): string {
  return new Date(`${valor}:00-05:00`).toISOString();
}
