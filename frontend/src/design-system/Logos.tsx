import { cx } from "./cx";

/** Logo del negocio: monitor con lupa y linea de pulso, mas el texto. Sigue el color del contenedor. */
export function LogoServitec({ className, claro, conTexto = true }: { className?: string; claro?: boolean; conTexto?: boolean }) {
  const trazo = claro ? "#E7EEF7" : "currentColor";
  return (
    <svg viewBox={conTexto ? "0 0 150 36" : "0 0 36 36"} className={cx("h-9", className)} role="img" aria-label="Servitec">
      <g fill="none" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <rect x="3" y="4" width="28" height="20" rx="2.5" stroke={trazo} />
        <path d="M13 30 H21 M17 24 V30" stroke={trazo} />
        <path d="M7 15 H11 L13 10 L16 19 L18 14 H21" stroke="#0EA5C6" />
        <circle cx="25.5" cy="13.5" r="3.5" stroke={trazo} />
        <path d="M28 16 L30 18" stroke={trazo} />
      </g>
      {conTexto && (
        <text x="40" y="25" fill={trazo} style={{ font: "600 19px 'IBM Plex Sans', sans-serif" }}>
          Servitec
        </text>
      )}
    </svg>
  );
}

/** Marca del producto: "Diagnost" en el color del titulo e "IA" en el acento del administrador. */
export function LogoDiagnostia({ className, soloIsotipo }: { className?: string; soloIsotipo?: boolean }) {
  return (
    <span className={cx("inline-flex items-center gap-1.5", className)}>
      <svg viewBox="0 0 32 32" className="size-6" aria-hidden fill="none" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <circle cx="13" cy="13" r="8" stroke="currentColor" />
        <circle cx="13" cy="13" r="2.4" fill="var(--dg-acento-texto)" stroke="none" />
        <path d="M18.8 18.8 L21.5 21.5 L23.5 18.5 L25.5 26 L28 23.5" stroke="currentColor" />
      </svg>
      {!soloIsotipo && (
        <span className="font-semibold text-titulo">
          Diagnost<span className="text-[var(--dg-acento-texto)]">IA</span>
        </span>
      )}
    </span>
  );
}
