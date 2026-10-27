// Aplica el tema guardado antes de pintar la pagina (evita el destello claro en modo oscuro).
try {
  var tema = localStorage.getItem("dg-tema");
  if (tema === "oscuro" || (!tema && matchMedia("(prefers-color-scheme: dark)").matches)) {
    document.documentElement.dataset.tema = "oscuro";
  }
} catch (e) {
  /* sin almacenamiento: tema claro */
}
