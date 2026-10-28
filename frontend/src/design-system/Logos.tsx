import { cx } from "./cx";

type VarianteLogo = "tema" | "negativo";

/**
 * Logo de DiagnostIA (engranaje, laptop con cerebro y "DiagnostIA"), con fondo transparente.
 * - "tema": sobre fondos neutros; muestra la version clara u oscura segun el tema activo.
 * - "negativo": sobre fondos de color (barra lateral, panel del login); el engranaje va en blanco.
 * El alto se fija con `className` (por defecto h-8).
 */
export function LogoDiagnostia({ className, variante = "tema" }: { className?: string; variante?: VarianteLogo }) {
  const clases = cx("inline-block w-auto max-w-full", className ?? "h-8");
  if (variante === "negativo") return <img src="/logo-diagnostia-negativo.png" alt="DiagnostIA" className={clases} />;
  return (
    <>
      <img src="/logo-diagnostia.png" alt="DiagnostIA" className={cx("logo-tema-claro", clases)} />
      <img src="/logo-diagnostia-oscuro.png" alt="DiagnostIA" className={cx("logo-tema-oscuro", clases)} />
    </>
  );
}
