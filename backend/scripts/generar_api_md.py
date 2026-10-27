"""Genera docs/api.md desde el esquema OpenAPI de la app: `uv run python -m scripts.generar_api_md` (desde backend/)."""

from pathlib import Path

from app.main import app

DESTINO = Path(__file__).resolve().parents[2] / "docs" / "api.md"
METODOS = ("get", "post", "put", "patch", "delete")


def rol(operacion: dict[str, object], ruta: str) -> str:
    if ruta.startswith("/api/v1/admin"):
        return "Administrador"
    if ruta.startswith("/api/v1/tecnico"):
        return "Técnico" if "fotos" not in ruta and "historial" not in ruta else "Personal"
    if ruta.startswith(("/api/v1/publico", "/api/v1/confirmaciones", "/api/v1/salud")) or ruta.endswith(
        ("login", "refresh")
    ):
        return "Público" if "seguimiento" not in ruta and "ordenes" not in ruta else "Sesión pública"
    return "Personal"


def main() -> None:
    esquema = app.openapi()
    lineas = [
        "# API REST de DiagnostIA (`/api/v1`)",
        "",
        "Generado desde OpenAPI con `backend/scripts/generar_api_md.py`. La documentación interactiva está en",
        '`/api/docs` en desarrollo. Todas las respuestas son JSON; el dinero viaja como cadena decimal (`"140.00"`),',
        'las fechas en ISO 8601 con zona y los errores con el formato `{"error": {"codigo", "mensaje", "campo"}}`.',
        "Los métodos que modifican datos exigen la cabecera `X-Requested-With: DiagnostIA`.",
        "",
        "| Método | Ruta | Acceso | Descripción | Respuesta |",
        "|:--|:--|:--|:--|:--|",
    ]
    for ruta, operaciones in sorted(esquema["paths"].items()):
        for metodo in METODOS:
            if metodo not in operaciones:
                continue
            op = operaciones[metodo]
            exito = next((c for c in op.get("responses", {}) if c.startswith("2")), "200")
            descripcion = op.get("summary", "").strip()
            lineas.append(
                f"| {metodo.upper()} | `{ruta.removeprefix('/api/v1')}` | {rol(op, ruta)} | {descripcion} | {exito} |"
            )
    lineas += ["", "## Esquemas", ""]
    for nombre, definicion in sorted(esquema["components"]["schemas"].items()):
        campos = ", ".join(f"`{c}`" for c in definicion.get("properties", {}))
        lineas.append(f"- **{nombre}**: {campos or definicion.get('type', '')}")
    DESTINO.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(f"Escrito {DESTINO}")


if __name__ == "__main__":
    main()
