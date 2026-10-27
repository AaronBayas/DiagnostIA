import type { EstadoOrden, EstadoReparacion } from "@/api/tipos";

export const ETAPAS: EstadoReparacion[] = ["RECIBIDO", "DIAGNOSTICO", "EN_REPARACION", "PRUEBAS", "LISTO"];

export const NOMBRE_ESTADO: Record<EstadoReparacion, string> = {
  RECIBIDO: "Recibido",
  DIAGNOSTICO: "Diagnóstico",
  EN_REPARACION: "En reparación",
  PRUEBAS: "Pruebas",
  LISTO: "Listo",
  CANCELADO: "Cancelado",
};

/** Clases de Tailwind que salen de los tokens del estado (seccion 11.2). */
export const COLOR_ESTADO: Record<EstadoReparacion, { texto: string; fondo: string; punto: string; barra: string }> = {
  RECIBIDO: { texto: "text-recibido", fondo: "bg-recibido-fondo", punto: "bg-recibido", barra: "bg-recibido" },
  DIAGNOSTICO: { texto: "text-diagnostico", fondo: "bg-diagnostico-fondo", punto: "bg-diagnostico", barra: "bg-diagnostico" },
  EN_REPARACION: { texto: "text-reparacion", fondo: "bg-reparacion-fondo", punto: "bg-reparacion", barra: "bg-reparacion" },
  PRUEBAS: { texto: "text-pruebas", fondo: "bg-pruebas-fondo", punto: "bg-pruebas", barra: "bg-pruebas" },
  LISTO: { texto: "text-listo", fondo: "bg-listo-fondo", punto: "bg-listo", barra: "bg-listo" },
  CANCELADO: { texto: "text-cancelado", fondo: "bg-cancelado-fondo", punto: "bg-cancelado", barra: "bg-cancelado" },
};

/** Frases para el cliente (seccion 10.6). */
export const FRASE_CLIENTE: Record<EstadoReparacion, { titulo: string; sigue: string }> = {
  RECIBIDO: { titulo: "Recibimos tu equipo", sigue: "El técnico revisará tu equipo para identificar la falla." },
  DIAGNOSTICO: { titulo: "Estamos identificando la falla", sigue: "Te enviaremos una orden de trabajo para que la autorices." },
  EN_REPARACION: { titulo: "Tu equipo está en reparación", sigue: "Al terminar haremos pruebas para confirmar que todo funcione." },
  PRUEBAS: { titulo: "Estamos haciendo las pruebas finales", sigue: "Te avisaremos por WhatsApp cuando esté listo para retirar." },
  LISTO: { titulo: "Tu equipo está listo para retirar", sigue: "Acércate al local con tu código de seguimiento." },
  CANCELADO: { titulo: "Tu reparación fue cancelada", sigue: "Te contactaremos para coordinar la devolución." },
};

export const NOMBRE_ORDEN: Record<EstadoOrden, string> = {
  BORRADOR: "Borrador",
  ENVIADA: "Enviada",
  ACEPTADA: "Aceptada",
  RECHAZADA: "Rechazada",
  REEMPLAZADA: "Reemplazada",
};

export const TONO_ORDEN: Record<EstadoOrden, "neutro" | "info" | "exito" | "peligro" | "advertencia"> = {
  BORRADOR: "neutro",
  ENVIADA: "advertencia",
  ACEPTADA: "exito",
  RECHAZADA: "peligro",
  REEMPLAZADA: "neutro",
};

export const NOMBRE_ITEM = { MANO_OBRA: "Mano de obra", REPUESTO: "Repuesto", OTRO: "Otro" } as const;

export const NOMBRE_AVISO = {
  CONFIRMACION_INGRESO: "Confirmación de ingreso",
  ORDEN_SERVICIO: "Ingreso registrado",
  CAMBIO_ESTADO: "Cambio de estado",
  ORDEN_TRABAJO_ENVIADA: "Orden de trabajo enviada",
  AVISO_FINALIZACION: "Equipo listo",
} as const;

export const NOMBRE_ENVIO = { PENDIENTE: "Pendiente", ENVIADO: "Enviado", ENTREGADO: "Entregado", FALLIDO: "Falló" } as const;
