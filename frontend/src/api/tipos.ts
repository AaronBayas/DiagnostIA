/** Alias legibles sobre los tipos generados desde OpenAPI (`npm run tipos`). */

import type { components } from "@/types/api";

type S = components["schemas"];

export type Usuario = S["UsuarioActualSalida"];
export type Rol = Usuario["rol"];
export type CuentaRecuperacion = S["RecuperacionSalida"];
export type TipoDispositivo = S["TipoSalida"];
export type Marca = S["MarcaSalida"];
export type DanioCatalogo = S["DanioCatalogoSalida"];
export type Tecnico = S["TecnicoSalida"];
export type TecnicoCreado = S["TecnicoCreadoSalida"];
export type TecnicoDisponible = S["TecnicoDisponibleSalida"];
export type TicketFila = S["TicketFila"];
export type PaginaTickets = S["Pagina_TicketFila_"];
export type TicketDetalle = S["TicketDetalle"];
export type DetalleCompleto = S["DetalleCompletoSalida"];
export type Etapa = S["EtapaSalida"];
export type EstadoReparacion = TicketFila["estado"];
export type DiagnosticoIA = S["DiagnosticoIASalida"];
export type DetalleIA = S["DetalleIASalida"];
export type PasoReparacion = S["PasoReparacionSalida"];
export type DiagnosticoFinal = S["DiagnosticoFinalSalida"];
export type Orden = S["OrdenSalida"];
export type LineaOrden = S["LineaSalida"];
export type EstadoOrden = Orden["estado"];
export type TipoItem = LineaOrden["tipo"];
export type NotificacionCliente = S["NotificacionClienteSalida"];
export type Bandeja = S["BandejaSalida"];
export type Historial = S["HistorialSalida"];
export type DashboardAdmin = S["DashboardAdminSalida"];
export type DashboardTecnico = S["DashboardTecnicoSalida"];
export type Rendimiento = S["RendimientoSalida"];
export type FilaRendimiento = S["RendimientoTecnico"];
export type PeriodoRendimiento = Rendimiento["periodo"];
export type Formulario = S["FormularioIngreso"];
export type Confirmacion = S["ConfirmacionSalida"];
export type ClienteEncontrado = S["ClienteEncontrado"];
export type DispositivoEncontrado = S["DispositivoEncontrado"];
export type ArchivoTemporal = S["ArchivoTemporalSalida"];
export type EnvioOrden = S["EnvioOrdenSalida"];
export type ConfiguracionPublica = S["ConfiguracionPublica"];
export type Terminos = S["TerminosSalida"];
export type Seguimiento = S["SeguimientoSalida"];
export type OrdenPendiente = S["OrdenPendientePublica"];
export type OrdenPublica = S["OrdenPublica"];
export type ConfirmacionPublica = S["ConfirmacionPublicaSalida"];
