/** Diseno adaptable: ninguna pantalla se desborda a lo ancho de 320 a 1920 px.
 *  Corre despues de flujos.spec.ts (orden alfabetico, un solo worker), que deja tickets con todas las etapas. */

import { expect, test, type Page } from "@playwright/test";

import { ADMIN, ingresar } from "./apoyo";

const ANCHOS = [320, 360, 390, 768, 1024, 1440, 1920];
const PESTANAS = [
  "resumen",
  "fotos",
  "diagnostico-ia",
  "diagnostico-final",
  "orden-trabajo",
  "notificaciones",
  "historial",
];

/** Ancho que sobra fuera de la pantalla y los elementos que lo causan (fuera de contenedores con scroll propio). */
async function desborde(page: Page) {
  return page.evaluate(() => {
    const dentroDeScroll = (el: Element) => {
      for (let p = el.parentElement; p && p !== document.body; p = p.parentElement) {
        if (["auto", "scroll", "hidden", "clip"].includes(getComputedStyle(p).overflowX)) return true;
      }
      return false;
    };
    const fuera: string[] = [];
    for (const el of document.body.querySelectorAll("*")) {
      const r = el.getBoundingClientRect();
      if (r.width && r.right > window.innerWidth + 1 && !dentroDeScroll(el))
        fuera.push(`${el.tagName.toLowerCase()} "${(el.textContent ?? "").trim().slice(0, 30)}"`);
    }
    const doc = document.documentElement;
    return { sobra: doc.scrollWidth - doc.clientWidth, fuera: fuera.slice(0, 3) };
  });
}

async function revisar(page: Page, ruta: string, preparar?: () => Promise<void>) {
  const problemas: string[] = [];
  for (const ancho of ANCHOS) {
    await page.setViewportSize({ width: ancho, height: 800 });
    await page.goto(ruta);
    await preparar?.();
    await page.waitForLoadState("networkidle");
    const m = await desborde(page);
    if (m.sobra > 0) problemas.push(`${ruta} @${ancho}px: sobran ${m.sobra}px por ${m.fuera.join(", ")}`);
  }
  return problemas;
}

test("ninguna pantalla se desborda a lo ancho de 320 a 1920 px", async ({ page, browser }) => {
  test.setTimeout(420_000); // 20 rutas x 7 anchos
  const problemas: string[] = [];

  for (const ruta of ["/login", "/recuperar-contrasena", "/seguimiento", "/terminos", "/ruta-inexistente"]) {
    problemas.push(...(await revisar(page, ruta)));
  }

  await ingresar(page, ADMIN.usuario, ADMIN.clave);
  const lista = await (await page.request.get("/api/v1/admin/tickets?pagina=1")).json();
  const codigo: string = lista.elementos[0].codigo;
  for (const ruta of [
    "/admin",
    "/admin/tickets",
    "/admin/tecnicos",
    "/admin/perfil",
    ...PESTANAS.map((p) => `/admin/tickets/${codigo}/${p}`),
  ]) {
    problemas.push(...(await revisar(page, ruta)));
  }

  // Portal del cliente con el codigo y los 4 ultimos digitos del telefono del ticket
  const detalle = await (await page.request.get(`/api/v1/admin/tickets/${codigo}`)).json();
  // Otra IP de cliente: el escenario 7 de flujos.spec.ts deja bloqueada por 15 min la IP de las pruebas
  const cliente = await (
    await browser.newContext({ extraHTTPHeaders: { "X-Forwarded-For": "203.0.113.7" } })
  ).newPage();
  problemas.push(
    ...(await revisar(cliente, `/seguimiento?codigo=${codigo}`, async () => {
      if (!cliente.url().includes("/seguimiento/estado")) {
        await cliente
          .getByLabel("Últimos 4 dígitos de tu teléfono")
          .fill(String(detalle.resumen.cliente.telefono).slice(-4));
        await cliente.getByRole("button", { name: "Consultar estado" }).click();
        await cliente.waitForURL(/\/seguimiento\/estado/);
      }
    })),
  );

  expect(problemas).toEqual([]);
});
