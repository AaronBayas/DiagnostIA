import { defineConfig, devices } from "@playwright/test";

/**
 * E2E contra el stack levantado con `docker compose up` (IA_PROVEEDOR=falso para el flujo 4).
 * Variables: E2E_URL (por defecto http://localhost:5173) y MAILPIT_URL (http://localhost:8025).
 */
export default defineConfig({
  testDir: "./e2e",
  fullyParallel: false,
  workers: 1,
  timeout: 90_000,
  expect: { timeout: 15_000 },
  reporter: [["list"], ["html", { open: "never" }]],
  use: {
    baseURL: process.env.E2E_URL ?? "http://localhost:5173",
    locale: "es-EC",
    timezoneId: "America/Guayaquil",
    trace: "retain-on-failure",
  },
  projects: [
    { name: "escritorio", use: { ...devices["Desktop Chrome"], viewport: { width: 1440, height: 900 } } },
    { name: "movil", use: { ...devices["Pixel 7"], viewport: { width: 390, height: 844 } }, grep: /@movil/ },
  ],
});
