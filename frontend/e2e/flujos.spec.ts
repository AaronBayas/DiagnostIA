/** E2E de la seccion 16: flujos 1 a 8, en orden y compartiendo estado. */

import { expect, test, type Page } from "@playwright/test";

import { ADMIN, FOTO, copiaIngreso, ingresar, salir, sinViolaciones, unico } from "./apoyo";

test.describe.configure({ mode: "serial" });

const id = unico();
// Los nombres solo admiten letras: el sufijo unico se escribe sin digitos
const idLetras = id.replace(/\d/g, (d) => "abcdefghij"[Number(d)]);
const estado = { usuario: "", provisional: "", clave: "Taller2026x", codigo: "", correo: `cliente.${id}@correo.ec`, telefono: `0991${id.replace(/\D/g, "0").padEnd(6, "0").slice(0, 6)}` };
const ultimos4 = () => estado.telefono.slice(-4);

async function registrarIngreso(page: Page, serial: string): Promise<string> {
  await page.goto("/tecnico/nuevo-ingreso");
  await page.getByLabel("Nombre completo").fill(`Cliente Prueba ${idLetras}`);
  await page.getByLabel("Teléfono / WhatsApp").fill(estado.telefono);
  await page.getByLabel("Correo").fill(estado.correo);
  await page.getByLabel("Tipo").selectOption({ label: "Laptop" });
  await page.getByLabel("Marca", { exact: true }).click();
  await page.getByRole("option", { name: "Lenovo" }).click();
  await page.getByRole("textbox", { name: /^Número de serie/ }).fill(serial);
  await page.getByLabel("Daño reportado").selectOption({ label: "No enciende" });
  await page.getByLabel("Síntomas reportados").fill("No enciende y la pantalla queda negra");
  await expect(page.getByLabel("Técnico responsable")).not.toHaveValue("");
  // Las tres zonas son obligatorias
  for (const zona of ["Vista general", "Zona afectada", "Otra zona afectada"]) {
    await page.getByLabel(`Foto: ${zona}`).setInputFiles(FOTO);
    await expect(page.getByAltText(`Vista previa: ${zona}`)).toBeVisible();
  }
  // v1.8: el cliente acepta los terminos en el local; sin la casilla no se guarda
  await expect(page.getByRole("button", { name: /Confirmar por el cliente/ })).toHaveCount(0);
  const guardar = page.getByRole("button", { name: "Guardar ingreso" });
  await guardar.click();
  await expect(page.getByText("Marca que el cliente aceptó los términos y condiciones en el local.")).toBeVisible();
  await page.getByRole("checkbox", { name: /El cliente aceptó los términos y condiciones en el local/ }).check();
  await guardar.click();
  await expect(page.getByText(`Enviamos al correo del cliente (${estado.correo}) los datos registrados en el formulario.`)).toBeVisible();
  await expect(page.getByText("Ticket creado correctamente")).toBeVisible();

  const copia = await copiaIngreso(page.request, estado.correo);
  expect(copia).toContain("aceptaste en el local");
  expect(copia).not.toContain("/confirmar-ingreso/");
  return (await page.locator(".codigo-grande").innerText()).trim();
}

async function diagnosticoYOrden(page: Page, codigo: string, precio: string) {
  await page.goto(`/tecnico/tickets/${codigo}/diagnostico-ia`);
  await page.getByRole("button", { name: "Solicitar análisis" }).nth(1).click();
  await page.getByRole("dialog", { name: "¿Pasar el ticket a Diagnóstico?" }).getByRole("button", { name: "Sí" }).click();
  // Diagnostico general y pasos de reparacion por fase
  await expect(page.getByText("Procedimiento de reparación").first()).toBeVisible();
  await expect(page.getByText("Comprobación", { exact: true }).first()).toBeVisible();
  await page.getByRole("button", { name: "Aprobar" }).first().click();
  await expect(page.getByText("Se copió la sugerencia; revísala y guarda.")).toBeVisible();
  await page.getByRole("button", { name: "Guardar diagnóstico" }).click();
  await expect(page.getByText("Diagnóstico guardado")).toBeVisible();

  await page.goto(`/tecnico/tickets/${codigo}/orden-trabajo`);
  await page.getByRole("button", { name: "Crear orden de trabajo" }).click();
  await page.getByLabel("Descripción").first().fill("Diagnóstico y mano de obra");
  await page.getByLabel("Precio unitario").first().fill("12,555");
  await expect(page.getByText("Usa 10, 10,50 o 30,50")).toBeVisible();
  await page.getByLabel("Precio unitario").first().fill(precio);
  await page.getByRole("button", { name: "Enviar orden de trabajo" }).click();
  await page.getByRole("button", { name: "Confirmar envío" }).click();
  await expect(page.getByText(/Esperando la respuesta del cliente/)).toBeVisible();
}

async function consultarComoCliente(page: Page, codigo: string) {
  await page.goto(`/seguimiento?codigo=${codigo}`);
  await expect(page.getByLabel("Código de seguimiento")).toHaveValue(codigo);
  await page.getByLabel("Últimos 4 dígitos de tu teléfono").fill(ultimos4());
  await page.getByRole("button", { name: "Consultar estado" }).click();
  await expect(page).toHaveURL(/\/seguimiento\/estado/);
}

test("1. el administrador crea un técnico con dos especialidades y copia sus credenciales", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await ingresar(page, ADMIN.usuario, ADMIN.clave);
  await expect(page).toHaveURL(/\/admin$/);
  await sinViolaciones(page);
  await page.goto("/admin/tecnicos");
  // Con la base vacia tambien aparece el boton del estado vacio: se usa el del encabezado
  await page.getByRole("button", { name: "Nuevo técnico" }).first().click();
  const dialogo = page.getByRole("dialog", { name: "Nuevo técnico" });
  await dialogo.getByLabel("Nombres").fill("Prueba");
  await dialogo.getByLabel("Primer apellido").fill(`Tec${idLetras}`);
  await dialogo.getByLabel("Segundo apellido").fill("Zeta");
  await dialogo.getByLabel("Correo").fill(`tec.${id}@diagnostia.ec`);
  await dialogo.getByLabel("Laptop").check();
  await dialogo.getByLabel("Monitor").check();
  await expect(dialogo.getByLabel("Usuario generado")).toHaveValue(`ptec${idLetras}z`.toLowerCase());
  await dialogo.getByRole("button", { name: "Crear técnico" }).click();
  const creado = page.getByRole("dialog", { name: "Técnico creado" });
  const codigos = creado.locator(".codigo");
  estado.usuario = (await codigos.nth(0).innerText()).trim();
  estado.provisional = (await codigos.nth(1).innerText()).trim();
  await creado.getByRole("button", { name: "Copiar credenciales" }).click();
  await expect(creado.getByRole("button", { name: "Copiado" })).toBeVisible();
  expect(await page.evaluate(() => navigator.clipboard.readText())).toBe(`${estado.usuario} / ${estado.provisional}`);
  await creado.getByRole("button", { name: "Finalizar" }).click();
  await expect(page.getByRole("cell", { name: estado.usuario })).toBeVisible();
  await sinViolaciones(page);
  await salir(page);
});

test("2. el técnico cambia la contraseña provisional en el primer ingreso", async ({ page }) => {
  await ingresar(page, estado.usuario, estado.provisional);
  await expect(page).toHaveURL(/\/cambiar-contrasena/);
  await sinViolaciones(page);
  await page.goto("/tecnico");
  await expect(page).toHaveURL(/\/cambiar-contrasena/);
  await page.getByLabel("Nueva contraseña").fill(estado.clave);
  await page.getByLabel("Confirmar contraseña").fill(estado.clave);
  await page.getByRole("button", { name: "Guardar y continuar" }).click();
  await expect(page).toHaveURL(/\/tecnico$/);
  await sinViolaciones(page);
});

test("3 a 5. ingreso con confirmación, IA, orden aceptada, hasta Listo y PDF", async ({ page, browser }) => {
  await ingresar(page, estado.usuario, estado.clave);
  estado.codigo = await registrarIngreso(page, `E2E-${id}`);
  await sinViolaciones(page);
  await diagnosticoYOrden(page, estado.codigo, "45,50");
  await expect(page.getByRole("button", { name: "Avanzar estado" })).toBeDisabled();
  await expect(page.getByText("Esperando que el cliente acepte la orden de trabajo")).toBeVisible();

  const cliente = await (await browser.newContext()).newPage();
  await consultarComoCliente(cliente, estado.codigo);
  await expect(cliente.getByRole("heading", { name: "Tu autorización es necesaria" })).toBeVisible();
  await expect(cliente.getByText("$10,00").first()).toBeVisible();
  await sinViolaciones(cliente);
  await cliente.getByRole("button", { name: "Aceptar orden de trabajo" }).click();
  await cliente.getByRole("button", { name: "Sí, aceptar" }).click();
  await expect(cliente.getByText("Gracias, continuamos con tu reparación")).toBeVisible();

  for (const destino of ["En reparación", "Pruebas", "Listo"]) {
    await page.goto(`/tecnico/tickets/${estado.codigo}/resumen`);
    await page.getByRole("button", { name: "Avanzar estado" }).click();
    await page.getByRole("button", { name: "Confirmar avance" }).click();
    await expect(page.getByText(`El ticket pasó a ${destino}`)).toBeVisible();
  }
  await cliente.getByRole("button", { name: "Actualizar ahora" }).click();
  await expect(cliente.getByRole("heading", { name: "Listo para retirar", exact: true })).toBeVisible();
  const descarga = cliente.waitForEvent("download");
  await cliente.getByRole("link", { name: "Descargar orden de trabajo (PDF)" }).click();
  expect((await descarga).suggestedFilename()).toMatch(/\.pdf$/);
  await cliente.close();
});

test("6. corrección con versión 2 y rechazo del cliente: ticket cancelado", async ({ page, browser }) => {
  await ingresar(page, estado.usuario, estado.clave);
  const codigo = await registrarIngreso(page, `E2E-V2-${id}`);
  await diagnosticoYOrden(page, codigo, "30");
  await page.getByRole("button", { name: "Crear nueva versión" }).click();
  await page.getByRole("button", { name: "Agregar línea" }).click();
  await page.getByLabel("Descripción").nth(1).fill("Bisagra");
  await page.getByLabel("Precio unitario").nth(1).fill("12,50");
  await page.getByRole("button", { name: "Enviar orden de trabajo" }).click();
  await page.getByRole("button", { name: "Confirmar envío" }).click();
  await expect(page.getByRole("tab", { name: /Versión 1/ })).toContainText("Reemplazada");

  const cliente = await (await browser.newContext()).newPage();
  await consultarComoCliente(cliente, codigo);
  await expect(cliente.getByRole("heading", { name: "Actualizamos tu orden de trabajo" })).toBeVisible();
  await expect(cliente.getByText("Nueva", { exact: true })).toBeVisible();
  await cliente.getByRole("button", { name: "Rechazar" }).click();
  await cliente.getByRole("button", { name: "Sí, rechazar y cancelar la reparación" }).click();
  await expect(cliente.getByRole("heading", { name: "Tu reparación fue cancelada" })).toBeVisible();
  await sinViolaciones(cliente);
  await cliente.close();

  await page.goto(`/tecnico/tickets/${codigo}/resumen`);
  await expect(page.getByText(/Ticket cancelado por rechazo de la orden de trabajo \(versión 2\)/)).toBeVisible();
  await expect(page.getByRole("button", { name: "Avanzar estado" })).toHaveCount(0);
});

test("7. el portal se bloquea tras 5 intentos fallidos @movil", async ({ page }) => {
  // IP simulada propia de esta corrida, para que el bloqueo por IP no afecte a los demas flujos
  await page.setExtraHTTPHeaders({ "X-Forwarded-For": `10.${Date.now() % 250}.${Math.floor(Math.random() * 250)}.7` });
  await page.goto("/seguimiento");
  await sinViolaciones(page);
  const codigo = `ZZ${id}`.toUpperCase().slice(0, 8).replace(/[^A-Z0-9]/g, "Z");
  for (let i = 1; i <= 5; i++) {
    await page.getByLabel("Código de seguimiento").fill(codigo);
    await page.getByLabel("Últimos 4 dígitos de tu teléfono").fill("0000");
    await page.getByRole("button", { name: "Consultar estado" }).click();
    if (i < 5) await expect(page.getByText(`Intento ${i} de 5`)).toBeVisible();
  }
  await expect(page.getByText("Demasiados intentos")).toBeVisible();
  await expect(page.getByRole("button", { name: "Consultar estado" })).toBeDisabled();
  const ancho = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(ancho).toBeLessThanOrEqual(page.viewportSize()!.width);
});

test("8. accesibilidad de las pantallas públicas y del personal", async ({ page }) => {
  for (const ruta of ["/login", "/terminos", "/seguimiento", "/ruta-inexistente"]) {
    await page.goto(ruta);
    await page.waitForLoadState("networkidle");
    await sinViolaciones(page);
  }
  await ingresar(page, ADMIN.usuario, ADMIN.clave);
  for (const ruta of ["/admin", "/admin/tickets", `/admin/tickets/${estado.codigo}/resumen`, "/admin/tecnicos", "/admin/perfil"]) {
    await page.goto(ruta);
    await page.waitForLoadState("networkidle");
    await sinViolaciones(page);
  }
  await salir(page);
  await ingresar(page, estado.usuario, estado.clave);
  for (const pestana of ["resumen", "fotos", "diagnostico-ia", "diagnostico-final", "orden-trabajo", "notificaciones", "historial"]) {
    await page.goto(`/tecnico/tickets/${estado.codigo}/${pestana}`);
    await page.waitForLoadState("networkidle");
    await sinViolaciones(page);
  }
  for (const ruta of ["/tecnico/tickets", "/tecnico/nuevo-ingreso", "/tecnico/perfil"]) {
    await page.goto(ruta);
    await page.waitForLoadState("networkidle");
    await sinViolaciones(page);
  }
});
