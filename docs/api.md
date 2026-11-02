# API REST de DiagnostIA (`/api/v1`)

Generado desde OpenAPI con `backend/scripts/generar_api_md.py`. La documentación interactiva está en
`/api/docs` en desarrollo. Todas las respuestas son JSON; el dinero viaja como cadena decimal (`"140.00"`),
las fechas en ISO 8601 con zona y los errores con el formato `{"error": {"codigo", "mensaje", "campo"}}`.
Los métodos que modifican datos exigen la cabecera `X-Requested-With: DiagnostIA`.

| Método | Ruta | Acceso | Descripción | Respuesta |
|:--|:--|:--|:--|:--|
| GET | `/admin/dashboard` | Administrador | Dashboard | 200 |
| GET | `/admin/tecnicos` | Administrador | Listar Tecnicos | 200 |
| POST | `/admin/tecnicos` | Administrador | Crear Tecnico | 201 |
| GET | `/admin/tecnicos-disponibles` | Administrador | Disponibles Reasignar | 200 |
| GET | `/admin/tecnicos/usuario-sugerido` | Administrador | Usuario Sugerido | 200 |
| PATCH | `/admin/tecnicos/{usr_id}` | Administrador | Editar Tecnico | 200 |
| PATCH | `/admin/tecnicos/{usr_id}/estado` | Administrador | Estado Tecnico | 200 |
| POST | `/admin/tecnicos/{usr_id}/foto` | Administrador | Foto Tecnico | 200 |
| GET | `/admin/tecnicos/{usr_id}/tickets` | Administrador | Tickets Tecnico | 200 |
| GET | `/admin/tickets` | Administrador | Tickets | 200 |
| GET | `/admin/tickets/{codigo}` | Administrador | Detalle | 200 |
| PATCH | `/admin/tickets/{codigo}/tecnico` | Administrador | Reasignar | 200 |
| GET | `/archivos/usuarios/{usr_id}/foto` | Personal | Foto Usuario | 200 |
| POST | `/auth/cambiar-contrasena` | Personal | Cambiar Contrasena | 200 |
| POST | `/auth/login` | Público | Iniciar Sesion | 200 |
| POST | `/auth/logout` | Personal | Salir | 200 |
| GET | `/auth/me` | Personal | Yo | 200 |
| POST | `/auth/recuperacion/validar` | Personal | Validar Recuperacion | 200 |
| POST | `/auth/recuperar` | Personal | Solicitar Recuperacion | 200 |
| POST | `/auth/refresh` | Público | Renovar | 200 |
| POST | `/auth/restablecer` | Personal | Restablecer Contrasena | 200 |
| GET | `/catalogos/danios` | Personal | Danios | 200 |
| GET | `/catalogos/marcas` | Personal | Marcas | 200 |
| GET | `/catalogos/tipos-dispositivo` | Personal | Tipos | 200 |
| GET | `/confirmaciones/{token}` | Público | Ver Confirmacion | 200 |
| POST | `/confirmaciones/{token}/aceptar` | Público | Aceptar Ingreso | 200 |
| GET | `/contadores` | Personal | Contadores | 200 |
| GET | `/notificaciones` | Personal | Notificaciones | 200 |
| POST | `/notificaciones/leer-todas` | Personal | Leer Todas | 200 |
| POST | `/notificaciones/{nus_id}/leer` | Personal | Leer | 200 |
| GET | `/ordenes/{ort_id}/pdf` | Personal | Pdf Orden | 200 |
| GET | `/perfil` | Personal | Ver Perfil | 200 |
| PATCH | `/perfil` | Personal | Editar Perfil | 200 |
| POST | `/perfil/foto` | Personal | Subir Foto | 200 |
| GET | `/publico/configuracion` | Público | Configuracion | 200 |
| POST | `/publico/consultas` | Público | Consultar | 200 |
| GET | `/publico/ordenes/{version}/pdf` | Sesión pública | Pdf | 200 |
| POST | `/publico/ordenes/{version}/respuesta` | Sesión pública | Responder | 200 |
| POST | `/publico/salir` | Público | Salir | 200 |
| GET | `/publico/seguimiento` | Sesión pública | Seguimiento | 200 |
| GET | `/publico/terminos` | Público | Terminos | 200 |
| GET | `/salud` | Público | Salud | 200 |
| POST | `/tecnico/archivos/temporales` | Técnico | Subir Temporal | 201 |
| GET | `/tecnico/buscar` | Técnico | Buscar | 200 |
| GET | `/tecnico/clientes/buscar` | Técnico | Buscar Cliente | 200 |
| POST | `/tecnico/confirmaciones` | Técnico | Crear Confirmacion | 201 |
| GET | `/tecnico/confirmaciones/{cin_id}` | Técnico | Estado Confirmacion | 200 |
| POST | `/tecnico/confirmaciones/{cin_id}/anular` | Técnico | Anular Confirmacion | 200 |
| POST | `/tecnico/confirmaciones/{cin_id}/reenviar` | Técnico | Reenviar Confirmacion | 200 |
| POST | `/tecnico/confirmaciones/{cin_id}/ticket` | Técnico | Guardar Ingreso | 201 |
| GET | `/tecnico/dashboard` | Técnico | Dashboard | 200 |
| POST | `/tecnico/diagnosticos-ia/{dia_id}/validacion` | Técnico | Validar | 200 |
| GET | `/tecnico/dispositivos/buscar` | Técnico | Buscar Dispositivo | 200 |
| POST | `/tecnico/notificaciones-cliente/{ncl_id}/reintentar` | Técnico | Reintentar | 200 |
| PUT | `/tecnico/ordenes/{ort_id}/danio` | Técnico | Danio Orden | 200 |
| POST | `/tecnico/ordenes/{ort_id}/enviar` | Técnico | Enviar | 200 |
| PUT | `/tecnico/ordenes/{ort_id}/lineas` | Técnico | Lineas | 200 |
| GET | `/tecnico/tecnicos-disponibles` | Técnico | Tecnicos Disponibles | 200 |
| GET | `/tecnico/tickets` | Técnico | Mis Tickets | 200 |
| GET | `/tecnico/tickets/{codigo}` | Técnico | Detalle | 200 |
| GET | `/tecnico/tickets/{codigo}/diagnostico-final` | Técnico | Ver Final | 200 |
| PUT | `/tecnico/tickets/{codigo}/diagnostico-final` | Técnico | Guardar Final | 200 |
| GET | `/tecnico/tickets/{codigo}/diagnosticos-ia` | Técnico | Analisis | 200 |
| POST | `/tecnico/tickets/{codigo}/diagnosticos-ia` | Técnico | Solicitar Analisis | 202 |
| POST | `/tecnico/tickets/{codigo}/estado` | Técnico | Avanzar Estado | 200 |
| PUT | `/tecnico/tickets/{codigo}/fechas-estimadas` | Técnico | Fechas Estimadas | 200 |
| GET | `/tecnico/tickets/{codigo}/fotos/{posicion}` | Personal | Foto | 200 |
| GET | `/tecnico/tickets/{codigo}/historial` | Personal | Historial | 200 |
| GET | `/tecnico/tickets/{codigo}/notificaciones` | Técnico | Avisos | 200 |
| GET | `/tecnico/tickets/{codigo}/ordenes` | Técnico | Ordenes | 200 |
| POST | `/tecnico/tickets/{codigo}/ordenes` | Técnico | Crear Version | 201 |

## Esquemas

- **AceptarIngresoEntrada**: `acepta_terminos`
- **ArchivoTemporalSalida**: `clave`, `tipo_mime`, `tamano_bytes`
- **AvanceEntrada**: `nota`
- **BandejaSalida**: `elementos`, `sin_leer`
- **BaseIASalida**: `id`, `tipo`, `fecha`
- **Body_foto_tecnico_api_v1_admin_tecnicos__usr_id__foto_post**: `archivo`
- **Body_subir_foto_api_v1_perfil_foto_post**: `archivo`
- **Body_subir_temporal_api_v1_tecnico_archivos_temporales_post**: `archivo`
- **CambioContrasenaEntrada**: `nueva`, `confirmacion`, `actual`
- **CanalNotificacion**: string
- **CancelacionPublica**: `version`, `fecha`, `costo_revision`
- **CancelacionSalida**: `version`, `fecha`, `costo_revision`
- **CargaTecnico**: `id`, `nombre`, `foto_url`, `especialidades`, `tickets_activos`
- **ClienteDetalle**: `id`, `nombre_completo`, `telefono`, `correo`, `identificacion`
- **ClienteEncontrado**: `id`, `nombre_completo`, `telefono`, `correo`, `identificacion`
- **ClienteIngreso**: `nombre_completo`, `telefono`, `correo`, `identificacion`
- **ConfiguracionPublica**: `negocio`, `telefono`, `whatsapp`, `correo`, `direccion`, `horario`, `costo_revision`
- **ConfirmacionDetalle**: `fecha_aceptacion`, `terminos_version`, `ip_parcial`
- **ConfirmacionPendiente**: `id`, `correo`, `cliente`, `estado`, `fecha_expiracion`
- **ConfirmacionPublicaSalida**: `estado`, `cliente`, `telefono`, `correo`, `equipo`, `sintomas`, `condicion`, `accesorios`, `danio`, `tecnico`, `fecha`, `fecha_expiracion`, `terminos`, `taller`
- **ConfirmacionSalida**: `id`, `estado`, `correo`, `fecha_envio`, `fecha_expiracion`, `fecha_aceptacion`, `envio_estado`, `envio_error`, `formulario`, `codigo_ticket`
- **ConsultaEntrada**: `codigo`, `ultimos4`
- **ConsultaSalida**: `codigo`
- **ConteoEstado**: `estado`, `total`
- **DanioCatalogoSalida**: `id`, `nombre`
- **DanioOrdenEntrada**: `danio_encontrado`
- **DashboardAdminSalida**: `indicadores`, `por_estado`, `carga`, `tiempos`, `ultimos`
- **DashboardTecnicoSalida**: `contadores`, `activos`, `confirmaciones`
- **DetalleCompletoSalida**: `resumen`, `diagnosticos_ia`, `diagnostico_final`, `ordenes`, `notificaciones`, `historial`
- **DiagnosticoFinalEntrada**: `danio`, `procedimiento`, `notas`, `diagnostico_ia_id`
- **DiagnosticoFinalSalida**: `danio`, `procedimiento`, `notas`, `basado_en`, `autor`, `fecha_actualizacion`
- **DiagnosticoIASalida**: `id`, `tipo`, `estado`, `modelo`, `danio`, `procedimiento`, `confianza`, `nivel_confianza`, `referencias`, `mensaje_error`, `imagenes`, `validacion`, `validado_por`, `fecha_validacion`, `solicitado_por`, `fecha`, `latencia_ms`
- **DispositivoEncontrado**: `existe`, `equipo`, `ingresos`
- **EnvioOrdenSalida**: `orden`, `avisos`
- **EquipoDetalle**: `tipo`, `marca`, `modelo`, `color`, `serial`
- **EquipoIngreso**: `tipo_id`, `marca_id`, `marca_nueva`, `modelo`, `color`, `numero_serie`
- **EquipoPublico**: `tipo`, `marca`, `modelo`, `color`, `serial`, `fecha_ingreso`
- **EstadoConfirmacion**: string
- **EstadoEnvio**: string
- **EstadoOrdenTrabajo**: string
- **EstadoRegistro**: string
- **EstadoReparacion**: string
- **EstadoSolicitudIA**: string
- **EstadoTecnicoEntrada**: `estado`
- **EstadoValidacion**: string
- **EtapaSalida**: `estado`, `fecha_real`, `fecha_estimada`
- **EventoSalida**: `tipo`, `descripcion`, `autor`, `fecha`
- **FechasEstimadasEntrada**: `DIAGNOSTICO`, `EN_REPARACION`, `PRUEBAS`, `LISTO`
- **FormularioIngreso**: `cliente`, `equipo`, `recepcion`, `fotos`
- **FotoIngreso**: `posicion`, `clave`
- **FotoSalida**: `posicion`, `zona`, `url`
- **HTTPValidationError**: `detail`
- **HistorialSalida**: `eventos`, `ingresos_equipo`, `otros_equipos`
- **Indicadores**: `activos`, `variacion_semanal`, `finalizados_mes`, `variacion_mes_anterior`, `cancelados_mes`, `porcentaje_cancelados`
- **LineaEntrada**: `tipo`, `descripcion`, `cantidad`, `precio_unitario`
- **LineaPublica**: `descripcion`, `cantidad`, `precio_unitario`, `importe`, `cambio`, `antes`
- **LineaSalida**: `id`, `tipo`, `descripcion`, `cantidad`, `precio_unitario`, `total`
- **LineasEntrada**: `lineas`
- **LoginEntrada**: `usuario`, `contrasena`
- **MarcaSalida**: `id`, `nombre`
- **NotificacionClienteSalida**: `id`, `canal`, `tipo`, `destinatario`, `estado`, `intentos`, `mensaje_error`, `fecha`, `fecha_envio`
- **NotificacionUsuarioSalida**: `id`, `tipo`, `mensaje`, `codigo`, `leida`, `fecha`
- **NuevaVersionEntrada**: `copiar_vigente`
- **Ok**: `ok`
- **OrdenHistorialPublica**: `version`, `fecha`, `total`, `estado`
- **OrdenPendientePublica**: `version`, `numero`, `estado`, `fecha_envio`, `fecha_respuesta`, `total`, `costo_revision`, `lineas`, `danio_reportado`, `danio_encontrado`, `anterior`
- **OrdenPublica**: `version`, `numero`, `estado`, `fecha_envio`, `fecha_respuesta`, `total`, `costo_revision`, `lineas`, `danio_reportado`, `danio_encontrado`
- **OrdenSalida**: `id`, `numero`, `version`, `estado`, `cliente`, `identificacion`, `fecha_creacion`, `fecha_envio`, `fecha_respuesta`, `costo_revision`, `total`, `lineas`, `danio_reportado`, `danio_encontrado`
- **Pagina_TicketFila_**: `elementos`, `total`, `pagina`, `tamano`
- **PerfilEntrada**: `nombres`, `primer_apellido`, `segundo_apellido`, `correo`
- **Permiso**: `permitido`, `motivo`
- **PermisosTicket**: `avanzar`, `siguiente_estado`, `solicitar_ia`, `editar_diagnostico`, `crear_orden`, `editar_fechas`, `reasignar`
- **ReasignacionEntrada**: `tecnico_id`
- **RecepcionIngreso**: `sintomas`, `condicion`, `accesorios`, `tecnico_id`, `danio_id`, `danio_otro`
- **RecuperacionSalida**: `nombres`, `usuario`
- **ReferenciaSalida**: `tipo`, `titulo`, `url`, `fuente`
- **RespuestaOrdenEntrada**: `decision`
- **RestablecerContrasenaEntrada**: `nueva`, `confirmacion`, `token`
- **RolUsuario**: string
- **SeguimientoSalida**: `codigo`, `nombre_cliente`, `estado`, `equipo`, `etapas`, `orden_pendiente`, `historial_ordenes`, `version_aceptada`, `cancelacion`, `consultado`, `danio_reportado`, `danio_encontrado`
- **SolicitudIAEntrada**: `tipo`, `imagenes`
- **SolicitudRecuperacionEntrada**: `identificador`
- **TecnicoCreadoSalida**: `tecnico`, `contrasena_provisional`, `correo_enviado`
- **TecnicoDisponibleSalida**: `id`, `nombre`, `tickets_activos`, `es_usted`
- **TecnicoEntrada**: `nombres`, `primer_apellido`, `segundo_apellido`, `correo`, `especialidades`
- **TecnicoSalida**: `id`, `usuario`, `nombres`, `primer_apellido`, `segundo_apellido`, `nombre_completo`, `correo`, `foto_url`, `especialidades`, `tickets_activos`, `estado`
- **TerminosSalida**: `version`, `fecha_vigencia`, `contenido`
- **TicketCreadoSalida**: `codigo`
- **TicketDetalle**: `codigo`, `estado`, `fecha_ingreso`, `cliente`, `equipo`, `sintomas`, `condicion`, `accesorios`, `danio_reportado`, `tecnico`, `tipo_id`, `etapas`, `fotos`, `confirmacion`, `cancelacion`, `tiene_diagnostico_final`, `estado_ultima_orden`, `permisos`
- **TicketFila**: `codigo`, `estado`, `cliente`, `equipo`, `tipo`, `serial`, `tecnico`, `fecha_ingreso`
- **TiempoEstado**: `estado`, `segundos`
- **TipoAnalisisIA**: string
- **TipoItemOrden**: string
- **TipoNotificacionCliente**: string
- **TipoNotificacionUsuario**: string
- **TipoSalida**: `id`, `nombre`
- **TokenRecuperacionEntrada**: `token`
- **UsuarioActualSalida**: `id`, `usuario`, `nombres`, `primer_apellido`, `segundo_apellido`, `nombre_completo`, `correo`, `rol`, `foto_url`, `debe_cambiar_contrasena`, `especialidades`
- **UsuarioResumen**: `id`, `nombre`, `foto_url`
- **ValidacionEntrada**: `decision`
- **ValidationError**: `loc`, `msg`, `type`, `input`, `ctx`
