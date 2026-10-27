import { fileURLToPath } from "node:url";

import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

const destinoApi = process.env.VITE_API_PROXY ?? "http://localhost:8000";

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  // Se pre-empaquetan todas las dependencias para que Vite no las re-optimice a mitad de sesion
  optimizeDeps: {
    include: [
      "react",
      "react-dom/client",
      "react-router",
      "@tanstack/react-query",
      "react-hook-form",
      "@hookform/resolvers/zod",
      "zod",
      "lucide-react",
      "date-fns",
      "date-fns/locale",
    ],
  },
  server: {
    port: 5173,
    proxy: { "/api": { target: destinoApi, changeOrigin: false, xfwd: true } },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["./src/test/setup.ts"],
    include: ["src/**/*.test.{ts,tsx}"],
    css: false,
  },
});
