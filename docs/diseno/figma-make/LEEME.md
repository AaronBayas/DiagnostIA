# Exportación de Figma Make

Aquí va la exportación del proyecto de Figma Make (referencia visual, no código de producción):
<https://www.figma.com/make/GMZQCjvGbeTDenuyy0Kdax/Dise%C3%B1o-UX-UI>

La exportación (un `App.tsx`, su `index.css` y `servitec-logo.png`) no estaba disponible al construir el aplicativo. Las pantallas se construyeron con la sección 10 de la especificación (que manda sobre el diseño) y con los tokens de la sección 11.

Para completarla:

1. En Figma Make, exporta el proyecto como código.
2. Copia aquí los archivos exportados.
3. Si quieres usar el logo original, copia `servitec-logo.png` a `frontend/public/`. Hoy la app usa el SVG de `frontend/src/design-system/Logos.tsx`.
4. Compara cada pantalla con el Figma en 390 px y 1440 px, en claro y en oscuro, y anota las diferencias en `docs/decisiones.md`.
