/** Hooks de TanStack Query por recurso. Las pantallas nunca llaman a fetch directamente. */

import { keepPreviousData, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { api, parametros } from "./cliente";
import type {
  ArchivoTemporal,
  Bandeja,
  ClienteEncontrado,
  ConfiguracionPublica,
  Confirmacion,
  ConfirmacionPublica,
  CuentaRecuperacion,
  DashboardAdmin,
  DashboardTecnico,
  DetalleCompleto,
  DiagnosticoFinal,
  DiagnosticoIA,
  DispositivoEncontrado,
  EnvioOrden,
  Etapa,
  EstadoReparacion,
  Formulario,
  Historial,
  DanioCatalogo,
  Marca,
  NotificacionCliente,
  Orden,
  IngresoPresencial,
  PaginaTickets,
  PeriodoRendimiento,
  Rendimiento,
  Seguimiento,
  Tecnico,
  TecnicoCreado,
  TecnicoDisponible,
  Terminos,
  TicketDetalle,
  TicketFila,
  TipoDispositivo,
  TipoItem,
  Usuario,
} from "./tipos";

export const SONDEO_PORTAL = 30_000;
/** El cliente ve el cambio de estado poco despues de que el tecnico lo registra. */
export const SONDEO_SEGUIMIENTO = 10_000;
export const SONDEO_CONFIRMACION = 5_000;
export const SONDEO_IA = 2_000;

// ---------- Acceso y perfil ----------

export const claveUsuario = ["auth", "me"] as const;

export function useUsuarioActual() {
  return useQuery({ queryKey: claveUsuario, queryFn: () => api.get<Usuario>("/auth/me"), retry: false, staleTime: 60_000 });
}

export function useIniciarSesion() {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: (datos: { usuario: string; contrasena: string }) => api.post<Usuario>("/auth/login", datos),
    onSuccess: (usuario) => cliente.setQueryData(claveUsuario, usuario),
  });
}

export function useCerrarSesion() {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: () => api.post("/auth/logout"),
    onSettled: () => {
      cliente.clear();
    },
  });
}

export function useCambiarContrasena() {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: (datos: { actual?: string; nueva: string; confirmacion: string }) => api.post<Usuario>("/auth/cambiar-contrasena", datos),
    onSuccess: (usuario) => cliente.setQueryData(claveUsuario, usuario),
  });
}

/** Siempre responde igual, exista o no la cuenta. */
export function useSolicitarRecuperacion() {
  return useMutation({
    mutationFn: (identificador: string) => api.post<{ ok: boolean }>("/auth/recuperar", { identificador }),
  });
}

/** El token viaja en el cuerpo para que no quede en los registros del servidor. */
export function useValidarRecuperacion(token: string) {
  return useQuery({
    queryKey: ["auth", "recuperacion", token],
    queryFn: () => api.post<CuentaRecuperacion>("/auth/recuperacion/validar", { token }),
    enabled: token.length > 0,
    retry: false,
    staleTime: Infinity,
  });
}

export function useRestablecerContrasena() {
  return useMutation({
    mutationFn: (datos: { token: string; nueva: string; confirmacion: string }) =>
      api.post<{ ok: boolean }>("/auth/restablecer", datos),
  });
}

export function useEditarPerfil() {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: (datos: { nombres: string; primer_apellido: string; segundo_apellido: string | null; correo: string }) =>
      api.patch<Usuario>("/perfil", datos),
    onSuccess: (usuario) => cliente.setQueryData(claveUsuario, usuario),
  });
}

export function useSubirFotoPerfil() {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: (archivo: File) => api.subir<Usuario>("/perfil/foto", archivo),
    onSuccess: (usuario) => cliente.setQueryData(claveUsuario, usuario),
  });
}

// ---------- Comunes ----------

export function useTipos() {
  return useQuery({ queryKey: ["tipos"], queryFn: () => api.get<TipoDispositivo[]>("/catalogos/tipos-dispositivo"), staleTime: 3_600_000 });
}

export function useMarcas() {
  return useQuery({ queryKey: ["marcas"], queryFn: () => api.get<Marca[]>("/catalogos/marcas"), staleTime: 600_000 });
}

/** Danios comunes del tipo de equipo (catalogo de la migracion 0004). */
export function useDanios(tipoId: number | undefined) {
  return useQuery({
    queryKey: ["danios", tipoId],
    queryFn: () => api.get<DanioCatalogo[]>(`/catalogos/danios?tipo=${tipoId}`),
    enabled: Boolean(tipoId),
    staleTime: 3_600_000,
  });
}

export function useBandeja(habilitado: boolean) {
  return useQuery({
    queryKey: ["notificaciones"],
    queryFn: () => api.get<Bandeja>("/notificaciones"),
    refetchInterval: SONDEO_PORTAL,
    enabled: habilitado,
  });
}

export function useMarcarLeida() {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: (id: number | "todas") => api.post(id === "todas" ? "/notificaciones/leer-todas" : `/notificaciones/${id}/leer`),
    onSuccess: () => cliente.invalidateQueries({ queryKey: ["notificaciones"] }),
  });
}

export function useContadorActivos(habilitado: boolean) {
  return useQuery({
    queryKey: ["contadores"],
    queryFn: () => api.get<{ tickets_activos: number }>("/contadores"),
    refetchInterval: SONDEO_PORTAL,
    enabled: habilitado,
  });
}

// ---------- Administrador ----------

export type FiltrosAdmin = { q?: string; estado?: string; tecnico?: string; desde?: string; hasta?: string; pagina?: number };

export function useDashboardAdmin() {
  return useQuery({ queryKey: ["admin", "dashboard"], queryFn: () => api.get<DashboardAdmin>("/admin/dashboard"), refetchInterval: 60_000 });
}

export function useRendimiento(periodo: PeriodoRendimiento, fecha: string, tecnicoId: number | null) {
  return useQuery({
    queryKey: ["admin", "rendimiento", periodo, fecha, tecnicoId],
    queryFn: () => api.get<Rendimiento>(`/admin/rendimiento${parametros({ periodo, fecha, tecnico_id: tecnicoId })}`),
    placeholderData: keepPreviousData,
  });
}

export function useTicketsAdmin(filtros: FiltrosAdmin) {
  return useQuery({
    queryKey: ["admin", "tickets", filtros],
    queryFn: () => api.get<PaginaTickets>(`/admin/tickets${parametros(filtros)}`),
    placeholderData: keepPreviousData,
  });
}

export function useDetalleAdmin(codigo: string) {
  return useQuery({ queryKey: ["admin", "ticket", codigo], queryFn: () => api.get<DetalleCompleto>(`/admin/tickets/${codigo}`) });
}

export function useReasignar(codigo: string) {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: (tecnicoId: number) => api.patch<TicketDetalle>(`/admin/tickets/${codigo}/tecnico`, { tecnico_id: tecnicoId }),
    onSuccess: () => cliente.invalidateQueries({ queryKey: ["admin"] }),
  });
}

export function useDisponiblesAdmin(tipo: number | undefined) {
  return useQuery({
    queryKey: ["admin", "disponibles", tipo],
    queryFn: () => api.get<TecnicoDisponible[]>(`/admin/tecnicos-disponibles?tipo=${tipo}`),
    enabled: tipo !== undefined,
  });
}

export function useTecnicos() {
  return useQuery({ queryKey: ["admin", "tecnicos"], queryFn: () => api.get<Tecnico[]>("/admin/tecnicos") });
}

export function useTicketsDeTecnico(id: number | null) {
  return useQuery({
    queryKey: ["admin", "tecnicos", id, "tickets"],
    queryFn: () => api.get<TicketFila[]>(`/admin/tecnicos/${id}/tickets`),
    enabled: id !== null,
  });
}

export function useUsuarioSugerido(nombres: string, primer: string, segundo: string) {
  return useQuery({
    queryKey: ["admin", "usuario-sugerido", nombres, primer, segundo],
    queryFn: () =>
      api.get<{ usuario: string }>(
        `/admin/tecnicos/usuario-sugerido${parametros({ nombres, primer_apellido: primer, segundo_apellido: segundo })}`,
      ),
    enabled: nombres.trim().length > 0 && primer.trim().length > 0,
    staleTime: 10_000,
  });
}

export type DatosTecnico = { nombres: string; primer_apellido: string; segundo_apellido: string | null; correo: string; especialidades: number[] };

export function useGuardarTecnico() {
  const cliente = useQueryClient();
  return useMutation<Tecnico | TecnicoCreado, Error, { id?: number; datos: DatosTecnico }>({
    mutationFn: ({ id, datos }) =>
      id ? api.patch<Tecnico>(`/admin/tecnicos/${id}`, datos) : api.post<TecnicoCreado>("/admin/tecnicos", datos),
    onSuccess: () => cliente.invalidateQueries({ queryKey: ["admin"] }),
  });
}

export function useEstadoTecnico() {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: ({ id, estado }: { id: number; estado: "ACTIVO" | "INACTIVO" | "ELIMINADO" }) => api.patch<Tecnico>(`/admin/tecnicos/${id}/estado`, { estado }),
    onSuccess: () => cliente.invalidateQueries({ queryKey: ["admin"] }),
  });
}

// ---------- Tecnico ----------

export function useDashboardTecnico() {
  return useQuery({ queryKey: ["tecnico", "dashboard"], queryFn: () => api.get<DashboardTecnico>("/tecnico/dashboard"), refetchInterval: SONDEO_PORTAL });
}

export function useBusquedaRapida(texto: string) {
  return useQuery({
    queryKey: ["tecnico", "buscar", texto],
    queryFn: ({ signal }) => api.get<TicketFila[]>(`/tecnico/buscar${parametros({ q: texto })}`, signal),
    enabled: texto.trim().length >= 3,
  });
}

export function useMisTickets(filtros: { q?: string; estado?: string; orden?: string }) {
  return useQuery({
    queryKey: ["tecnico", "tickets", filtros],
    queryFn: () => api.get<PaginaTickets>(`/tecnico/tickets${parametros(filtros)}`),
    placeholderData: keepPreviousData,
  });
}

/** Mientras la orden espera la respuesta del cliente se consulta seguido: al aceptar se habilita "Avanzar estado" sin recargar. */
export function useTicket(codigo: string) {
  return useQuery({
    queryKey: ["ticket", codigo],
    queryFn: () => api.get<TicketDetalle>(`/tecnico/tickets/${codigo}`),
    refetchInterval: (consulta) => (consulta.state.data?.estado_ultima_orden === "ENVIADA" ? SONDEO_CONFIRMACION : false),
  });
}

function useInvalidarTicket(codigo: string) {
  const cliente = useQueryClient();
  return () => {
    void cliente.invalidateQueries({ queryKey: ["ticket", codigo] });
    void cliente.invalidateQueries({ queryKey: ["tecnico"] });
  };
}

export function useAvanzarEstado(codigo: string) {
  const invalidar = useInvalidarTicket(codigo);
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: (nota: string | null) => api.post<TicketDetalle>(`/tecnico/tickets/${codigo}/estado`, { nota }),
    onSuccess: (detalle) => {
      cliente.setQueryData(["ticket", codigo], detalle);
      invalidar();
    },
  });
}

export function useGuardarFechas(codigo: string) {
  const invalidar = useInvalidarTicket(codigo);
  return useMutation({
    mutationFn: (fechas: Record<"DIAGNOSTICO" | "EN_REPARACION" | "PRUEBAS" | "LISTO", string>) =>
      api.put<Etapa[]>(`/tecnico/tickets/${codigo}/fechas-estimadas`, fechas),
    onSuccess: invalidar,
  });
}

export function useDiagnosticosIA(codigo: string) {
  return useQuery({
    queryKey: ["ticket", codigo, "ia"],
    queryFn: () => api.get<DiagnosticoIA[]>(`/tecnico/tickets/${codigo}/diagnosticos-ia`),
    refetchInterval: (consulta) => (consulta.state.data?.some((d) => d.estado === "PENDIENTE") ? SONDEO_IA : false),
  });
}

export function useSolicitarIA(codigo: string) {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: (datos: { tipo: "IMAGEN" | "RECEPCION"; imagenes: number[] }) => api.post<DiagnosticoIA>(`/tecnico/tickets/${codigo}/diagnosticos-ia`, datos),
    onSuccess: () => cliente.invalidateQueries({ queryKey: ["ticket", codigo, "ia"] }),
  });
}

export function useValidarIA(codigo: string) {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: ({ id, decision }: { id: number; decision: "APROBADO" | "AJUSTADO" | "RECHAZADO" }) =>
      api.post<DiagnosticoIA>(`/tecnico/diagnosticos-ia/${id}/validacion`, { decision }),
    onSuccess: () => cliente.invalidateQueries({ queryKey: ["ticket", codigo, "ia"] }),
  });
}

export function useDiagnosticoFinal(codigo: string) {
  return useQuery({
    queryKey: ["ticket", codigo, "final"],
    queryFn: () => api.get<DiagnosticoFinal | null>(`/tecnico/tickets/${codigo}/diagnostico-final`),
  });
}

export function useGuardarFinal(codigo: string) {
  const cliente = useQueryClient();
  const invalidar = useInvalidarTicket(codigo);
  return useMutation({
    mutationFn: (datos: { danio: string; procedimiento: string; notas: string | null; diagnostico_ia_id: number | null }) =>
      api.put<DiagnosticoFinal>(`/tecnico/tickets/${codigo}/diagnostico-final`, datos),
    onSuccess: (final) => {
      cliente.setQueryData(["ticket", codigo, "final"], final);
      invalidar();
    },
  });
}

export function useOrdenes(codigo: string) {
  return useQuery({
    queryKey: ["ticket", codigo, "ordenes"],
    queryFn: () => api.get<Orden[]>(`/tecnico/tickets/${codigo}/ordenes`),
    refetchInterval: (consulta) => (consulta.state.data?.at(-1)?.estado === "ENVIADA" ? SONDEO_CONFIRMACION : false),
  });
}

export function useCrearVersion(codigo: string) {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: (copiar: boolean) => api.post<Orden>(`/tecnico/tickets/${codigo}/ordenes`, { copiar_vigente: copiar }),
    onSuccess: () => cliente.invalidateQueries({ queryKey: ["ticket", codigo, "ordenes"] }),
  });
}

export type LineaEditable = { tipo: TipoItem; descripcion: string; cantidad: string; precio_unitario: string };

export function useGuardarLineas(codigo: string) {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: ({ id, lineas }: { id: number; lineas: LineaEditable[] }) => api.put<Orden>(`/tecnico/ordenes/${id}/lineas`, { lineas }),
    onSuccess: (orden) =>
      cliente.setQueryData<Orden[]>(["ticket", codigo, "ordenes"], (actuales) => actuales?.map((o) => (o.id === orden.id ? orden : o))),
  });
}

/** Danio de la orden: null si se confirmo el reportado al ingreso; texto si se encontro otro. */
export function useGuardarDanioOrden(codigo: string) {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: ({ id, danio }: { id: number; danio: string | null }) =>
      api.put<Orden>(`/tecnico/ordenes/${id}/danio`, { danio_encontrado: danio }),
    onSuccess: (orden) =>
      cliente.setQueryData<Orden[]>(["ticket", codigo, "ordenes"], (actuales) => actuales?.map((o) => (o.id === orden.id ? orden : o))),
  });
}

export function useEnviarOrden(codigo: string) {
  const cliente = useQueryClient();
  const invalidar = useInvalidarTicket(codigo);
  return useMutation({
    mutationFn: (id: number) => api.post<EnvioOrden>(`/tecnico/ordenes/${id}/enviar`),
    onSuccess: () => {
      void cliente.invalidateQueries({ queryKey: ["ticket", codigo, "ordenes"] });
      void cliente.invalidateQueries({ queryKey: ["ticket", codigo, "avisos"] });
      invalidar();
    },
  });
}

export function useAvisosTicket(codigo: string) {
  return useQuery({
    queryKey: ["ticket", codigo, "avisos"],
    queryFn: () => api.get<NotificacionCliente[]>(`/tecnico/tickets/${codigo}/notificaciones`),
    refetchInterval: (consulta) => (consulta.state.data?.some((a) => a.estado === "PENDIENTE") ? SONDEO_CONFIRMACION : false),
  });
}

export function useReintentarAviso(codigo: string) {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => api.post<NotificacionCliente>(`/tecnico/notificaciones-cliente/${id}/reintentar`),
    onSettled: () => cliente.invalidateQueries({ queryKey: ["ticket", codigo, "avisos"] }),
  });
}

export function useHistorial(codigo: string) {
  return useQuery({ queryKey: ["ticket", codigo, "historial"], queryFn: () => api.get<Historial>(`/tecnico/tickets/${codigo}/historial`) });
}

// ---------- Ingreso ----------

export function useDisponibles(tipo: number | undefined) {
  return useQuery({
    queryKey: ["tecnico", "disponibles", tipo],
    queryFn: () => api.get<TecnicoDisponible[]>(`/tecnico/tecnicos-disponibles?tipo=${tipo}`),
    enabled: tipo !== undefined,
  });
}

export function useBuscarCliente(identificacion: string, telefono: string) {
  const id = /^\d{10}(\d{3})?$/.test(identificacion) ? identificacion : "";
  const tel = /^09\d{8}$/.test(telefono) ? telefono : "";
  return useQuery({
    queryKey: ["tecnico", "cliente", id, tel],
    queryFn: () => api.get<ClienteEncontrado | null>(`/tecnico/clientes/buscar${parametros({ identificacion: id, telefono: tel })}`),
    enabled: Boolean(id || tel),
  });
}

export function useBuscarSerial(serial: string) {
  return useQuery({
    queryKey: ["tecnico", "serial", serial],
    queryFn: () => api.get<DispositivoEncontrado>(`/tecnico/dispositivos/buscar${parametros({ serial })}`),
    enabled: serial.trim().length >= 4,
  });
}

export function useSubirTemporal() {
  return useMutation({ mutationFn: (archivo: File) => api.subir<ArchivoTemporal>("/tecnico/archivos/temporales", archivo) });
}

export function useCrearConfirmacion() {
  return useMutation({ mutationFn: (formulario: Formulario) => api.post<Confirmacion>("/tecnico/confirmaciones", formulario) });
}

export function useConfirmacion(id: number | null) {
  return useQuery({
    queryKey: ["confirmacion", id],
    queryFn: () => api.get<Confirmacion>(`/tecnico/confirmaciones/${id}`),
    enabled: id !== null,
    refetchInterval: (consulta) => (consulta.state.data?.estado === "PENDIENTE" ? SONDEO_CONFIRMACION : false),
    refetchOnWindowFocus: true,
  });
}

export function useAccionConfirmacion() {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: ({ id, accion }: { id: number; accion: "reenviar" | "anular" }) => api.post<Confirmacion>(`/tecnico/confirmaciones/${id}/${accion}`),
    onSuccess: (c) => cliente.setQueryData(["confirmacion", c.id], c),
  });
}

/** v1.8: guarda el ingreso de una vez (el cliente acepto los terminos en el local) y envia la copia por correo. */
export function useRegistrarIngreso() {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: (formulario: Formulario) => api.post<IngresoPresencial>("/tecnico/ingresos", { formulario, acepta_terminos: true }),
    onSuccess: () => cliente.invalidateQueries({ queryKey: ["tecnico"] }),
  });
}

export function useGuardarIngreso() {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: (id: number) => api.post<{ codigo: string }>(`/tecnico/confirmaciones/${id}/ticket`),
    onSuccess: () => cliente.invalidateQueries({ queryKey: ["tecnico"] }),
  });
}

// ---------- Portal publico ----------

export function useConfiguracionPublica() {
  return useQuery({ queryKey: ["publico", "configuracion"], queryFn: () => api.get<ConfiguracionPublica>("/publico/configuracion"), staleTime: 3_600_000 });
}

export function useTerminos() {
  return useQuery({ queryKey: ["publico", "terminos"], queryFn: () => api.get<Terminos>("/publico/terminos"), staleTime: 3_600_000 });
}

export function useConsultar() {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: (datos: { codigo: string; ultimos4: string }) => api.post<{ codigo: string }>("/publico/consultas", datos),
    onSuccess: () => cliente.removeQueries({ queryKey: ["publico", "seguimiento"] }),
  });
}

export function useSeguimiento() {
  return useQuery({
    queryKey: ["publico", "seguimiento"],
    queryFn: () => api.get<Seguimiento>("/publico/seguimiento"),
    refetchInterval: SONDEO_SEGUIMIENTO,
    retry: (intentos, error) => (error as { estado?: number }).estado !== 401 && intentos < 2,
  });
}

export function useResponderOrden() {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: ({ version, decision }: { version: number; decision: "ACEPTADA" | "RECHAZADA" }) =>
      api.post<Seguimiento>(`/publico/ordenes/${version}/respuesta`, { decision }),
    onSuccess: (datos) => cliente.setQueryData(["publico", "seguimiento"], datos),
  });
}

export function useSalirPortal() {
  const cliente = useQueryClient();
  return useMutation({
    mutationFn: () => api.post("/publico/salir"),
    onSettled: () => cliente.removeQueries({ queryKey: ["publico", "seguimiento"] }),
  });
}

export function useConfirmacionPublica(token: string) {
  return useQuery({ queryKey: ["publico", "confirmacion", token], queryFn: () => api.get<ConfirmacionPublica>(`/confirmaciones/${token}`), retry: false });
}

export function useAceptarIngreso(token: string) {
  return useMutation({ mutationFn: () => api.post(`/confirmaciones/${token}/aceptar`, { acepta_terminos: true }) });
}

export type { EstadoReparacion };
