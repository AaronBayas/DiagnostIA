import { useState } from "react";

import { iniciales } from "@/lib/formato";

import { cx } from "./cx";

const PALETA = ["bg-diagnostico-fondo text-diagnostico", "bg-listo-fondo text-listo", "bg-pruebas-fondo text-pruebas", "bg-reparacion-fondo text-reparacion", "bg-acento-suave text-acento-texto"];

function colorDe(nombre: string): string {
  let suma = 0;
  for (const c of nombre) suma = (suma + c.charCodeAt(0)) % 997;
  return PALETA[suma % PALETA.length];
}

/** Foto circular o iniciales con color derivado del nombre. */
export function Avatar({ nombre, foto, tamano = 40, className }: { nombre: string; foto?: string | null; tamano?: number; className?: string }) {
  const [fallo, setFallo] = useState(false);
  const estilo = { width: tamano, height: tamano, fontSize: Math.max(12, Math.round(tamano * 0.38)) };
  if (foto && !fallo) {
    return <img src={foto} alt="" style={estilo} onError={() => setFallo(true)} className={cx("shrink-0 rounded-full object-cover", className)} />;
  }
  return (
    <span aria-hidden style={estilo} className={cx("inline-flex shrink-0 items-center justify-center rounded-full font-semibold", colorDe(nombre), className)}>
      {iniciales(nombre)}
    </span>
  );
}
