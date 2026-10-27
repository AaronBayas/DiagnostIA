import AxeBuilder from "@axe-core/playwright";
import { expect, type APIRequestContext, type Page } from "@playwright/test";

export const ADMIN = { usuario: process.env.E2E_ADMIN ?? "admin", clave: process.env.E2E_ADMIN_CLAVE ?? "Admin2026!" };
const MAILPIT = process.env.MAILPIT_URL ?? "http://localhost:8025";
export const CABECERAS = { "X-Requested-With": "DiagnostIA" };

export const unico = () => Date.now().toString(36).slice(-5);

/** Imagen PNG valida de 1x1 para las fotos del ingreso. */
export const FOTO = {
  name: "foto.png",
  mimeType: "image/png",
  buffer: Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkaPhfDwAEWAHYH0QdQgAAAABJRU5ErkJggg==", "base64"),
};

export async function ingresar(page: Page, usuario: string, clave: string) {
  await page.goto("/login");
  await page.getByLabel("Usuario").fill(usuario);
  await page.getByLabel("Contraseña", { exact: true }).fill(clave);
  await page.getByRole("button", { name: "Ingresar" }).click();
  await page.waitForURL((url) => !url.pathname.startsWith("/login"));
}

export async function salir(page: Page) {
  await page.getByRole("button", { name: "Cerrar sesión" }).first().click();
  await expect(page).toHaveURL(/\/login/);
}

/** Busca en Mailpit el enlace de confirmacion mas reciente enviado a un correo. */
export async function enlaceConfirmacion(request: APIRequestContext, correo: string): Promise<string> {
  for (let intento = 0; intento < 30; intento++) {
    const lista = await (await request.get(`${MAILPIT}/api/v1/search?query=${encodeURIComponent(`to:${correo} subject:"Confirma el ingreso"`)}&limit=1`)).json();
    const id = lista.messages?.[0]?.ID;
    if (id) {
      const mensaje = await (await request.get(`${MAILPIT}/api/v1/message/${id}`)).json();
      const enlace = String(mensaje.Text).match(/https?:\/\/\S+\/confirmar-ingreso\/[\w-]+/);
      if (enlace) return new URL(enlace[0]).pathname;
    }
    await new Promise((r) => setTimeout(r, 1000));
  }
  throw new Error(`No llegó el correo de confirmación a ${correo}`);
}

export async function sinViolaciones(page: Page) {
  const resultado = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
  expect(resultado.violations.map((v) => `${v.id}: ${v.nodes.map((n) => n.target.join(" ")).join(", ")}`)).toEqual([]);
}
