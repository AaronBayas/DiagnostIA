/** Cliente HTTP tipado: cookies HttpOnly, cabecera anti-CSRF y renovacion automatica de la sesion. */

export const BASE_API = "/api/v1";

export class ErrorApi extends Error {
  constructor(
    public readonly estado: number,
    public readonly codigo: string,
    mensaje: string,
    public readonly campo: string | null = null,
    public readonly extra: Record<string, unknown> = {},
  ) {
    super(mensaje);
  }

  get sinConexion(): boolean {
    return this.estado === 0;
  }
}

type Metodo = "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
type Opciones = { cuerpo?: unknown; formulario?: FormData; senal?: AbortSignal; sinRenovar?: boolean };

let renovando: Promise<boolean> | null = null;
let alExpirar: (() => void) | null = null;

export function alExpirarSesion(fn: () => void): void {
  alExpirar = fn;
}

async function renovar(): Promise<boolean> {
  renovando ??= fetch(`${BASE_API}/auth/refresh`, {
    method: "POST",
    credentials: "same-origin",
    headers: { "X-Requested-With": "DiagnostIA" },
  })
    .then((r) => r.ok)
    .catch(() => false)
    .finally(() => {
      renovando = null;
    });
  return renovando;
}

async function leerError(respuesta: Response): Promise<ErrorApi> {
  try {
    const cuerpo = (await respuesta.json()) as { error?: Record<string, unknown> };
    const { codigo, mensaje, campo, ...extra } = cuerpo.error ?? {};
    return new ErrorApi(
      respuesta.status,
      String(codigo ?? "ERROR"),
      String(mensaje ?? "Tuvimos un problema al procesar tu solicitud."),
      (campo as string | null) ?? null,
      extra,
    );
  } catch {
    return new ErrorApi(respuesta.status, "ERROR", "Tuvimos un problema al consultar. Intenta de nuevo.");
  }
}

export async function solicitar<T>(metodo: Metodo, ruta: string, opciones: Opciones = {}): Promise<T> {
  const cabeceras: Record<string, string> = { "X-Requested-With": "DiagnostIA" };
  let cuerpo: BodyInit | undefined;
  if (opciones.formulario) cuerpo = opciones.formulario;
  else if (opciones.cuerpo !== undefined) {
    cabeceras["Content-Type"] = "application/json";
    cuerpo = JSON.stringify(opciones.cuerpo);
  }
  let respuesta: Response;
  try {
    respuesta = await fetch(`${BASE_API}${ruta}`, {
      method: metodo,
      headers: cabeceras,
      body: cuerpo,
      credentials: "same-origin",
      signal: opciones.senal,
    });
  } catch (error) {
    if ((error as Error).name === "AbortError") throw error;
    throw new ErrorApi(0, "SIN_CONEXION", "Parece que no tienes conexión.");
  }
  const esPublica = ruta.startsWith("/publico") || ruta.startsWith("/confirmaciones");
  if (respuesta.status === 401 && !opciones.sinRenovar && !esPublica && !ruta.startsWith("/auth/login")) {
    if (await renovar()) return solicitar<T>(metodo, ruta, { ...opciones, sinRenovar: true });
    alExpirar?.();
  }
  if (!respuesta.ok) throw await leerError(respuesta);
  if (respuesta.status === 204) return undefined as T;
  return (await respuesta.json()) as T;
}

export const api = {
  get: <T>(ruta: string, senal?: AbortSignal) => solicitar<T>("GET", ruta, { senal }),
  post: <T>(ruta: string, cuerpo?: unknown) => solicitar<T>("POST", ruta, { cuerpo: cuerpo ?? {} }),
  put: <T>(ruta: string, cuerpo: unknown) => solicitar<T>("PUT", ruta, { cuerpo }),
  patch: <T>(ruta: string, cuerpo: unknown) => solicitar<T>("PATCH", ruta, { cuerpo }),
  subir: <T>(ruta: string, archivo: File | Blob, nombre = "archivo") => {
    const formulario = new FormData();
    formulario.append(nombre, archivo);
    return solicitar<T>("POST", ruta, { formulario });
  },
};

export function parametros(valores: Record<string, string | number | null | undefined>): string {
  const p = new URLSearchParams();
  for (const [clave, valor] of Object.entries(valores)) {
    if (valor !== null && valor !== undefined && valor !== "") p.set(clave, String(valor));
  }
  const texto = p.toString();
  return texto ? `?${texto}` : "";
}
