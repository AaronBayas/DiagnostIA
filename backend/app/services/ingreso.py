"""Registro de ingreso con confirmacion del cliente (CU-05; RN-06 a RN-11, RN-22)."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.messaging.plantillas import ContextoMensaje, construir_mensaje
from app.adapters.messaging.puerto import ErrorEnvio
from app.adapters.storage.almacenamiento import preparar_imagen
from app.core.config import REINTENTOS_CODIGO, ZONAS_FOTO
from app.core.errores import NoEncontradoError, PermisoError, ReglaNegocioError, ValidacionError
from app.core.reloj import ahora, formatear_fecha_hora
from app.core.seguridad import generar_token_confirmacion, hash_token
from app.domain.enums import (
    CanalNotificacion,
    EstadoConfirmacion,
    EstadoEnvio,
    EstadoReparacion,
    TipoNotificacionCliente,
    TipoNotificacionUsuario,
)
from app.domain.valores import calcular_fechas_estimadas, enmascarar_serial, generar_codigo_seguimiento
from app.models import (
    Cliente,
    ConfirmacionIngreso,
    Dispositivo,
    ImagenTicket,
    Marca,
    NotificacionCliente,
    Ticket,
)
from app.repositories.catalogos import CatalogosRepositorio
from app.repositories.clientes import ClientesRepositorio, DispositivosRepositorio
from app.repositories.confirmaciones import ConfirmacionesRepositorio
from app.repositories.notificaciones import NotificacionesClienteRepositorio
from app.repositories.tickets import (
    FechasEstimadasRepositorio,
    HistorialRepositorio,
    ImagenesRepositorio,
    TicketsRepositorio,
)
from app.repositories.usuarios import UsuariosRepositorio
from app.schemas.tickets import (
    ArchivoTemporalSalida,
    ClienteEncontrado,
    ConfirmacionSalida,
    DispositivoEncontrado,
    EquipoDetalle,
    FormularioIngreso,
    IngresoPresencialEntrada,
    IngresoPresencialSalida,
)
from app.services.avisos import AvisosServicio, contexto_base
from app.services.contexto import Actor, Adaptadores
from app.services.mapeo import ticket_fila

CARPETA_TEMPORAL = "temporales"


class IngresoServicio:
    def __init__(self, sesion: AsyncSession, adaptadores: Adaptadores, avisos: AvisosServicio) -> None:
        self.s = sesion
        self.a = adaptadores
        self.avisos = avisos
        self.catalogos = CatalogosRepositorio(sesion)
        self.clientes = ClientesRepositorio(sesion)
        self.dispositivos = DispositivosRepositorio(sesion)
        self.confirmaciones = ConfirmacionesRepositorio(sesion)
        self.tickets = TicketsRepositorio(sesion)
        self.usuarios = UsuariosRepositorio(sesion)
        self.notificaciones = NotificacionesClienteRepositorio(sesion)

    # ----- Apoyo al formulario -----

    async def subir_temporal(self, contenido: bytes) -> ArchivoTemporalSalida:
        datos, mime, extension = preparar_imagen(contenido)
        clave = await self.a.almacenamiento.guardar(CARPETA_TEMPORAL, datos, extension)
        return ArchivoTemporalSalida(clave=clave, tipo_mime=mime, tamano_bytes=len(datos))

    async def buscar_cliente(
        self, identificacion: str | None, telefono: str | None
    ) -> ClienteEncontrado | None:
        cliente = None
        if identificacion:
            cliente = await self.clientes.por_identificacion(identificacion)
        if cliente is None and telefono:
            cliente = await self.clientes.por_telefono(telefono)
        if cliente is None:
            return None
        return ClienteEncontrado(
            id=cliente.cli_id,
            nombre_completo=cliente.cli_nombre_completo,
            telefono=cliente.cli_telefono,
            correo=cliente.cli_correo,
            identificacion=cliente.cli_identificacion,
        )

    async def buscar_dispositivo(self, serial: str) -> DispositivoEncontrado:
        dispositivo = await self.dispositivos.por_serial(serial)
        if dispositivo is None:
            return DispositivoEncontrado(existe=False, equipo=None, ingresos=[])
        ingresos = await self.tickets.del_dispositivo(dispositivo.dis_id)
        return DispositivoEncontrado(
            existe=True,
            equipo=EquipoDetalle(
                tipo=dispositivo.tipo.tdi_nombre,
                marca=dispositivo.marca.mar_nombre,
                modelo=dispositivo.dis_modelo,
                color=dispositivo.dis_color,
                serial=dispositivo.dis_numero_serie,
            ),
            ingresos=[ticket_fila(t) for t in ingresos],
        )

    # ----- Validacion -----

    async def _validar_formulario(self, f: FormularioIngreso, actor: Actor) -> None:
        tipo = await self.catalogos.tipo(f.equipo.tipo_id)
        if tipo is None:
            raise ReglaNegocioError("Elige un tipo de equipo válido.", "TIPO_INVALIDO", "equipo.tipo_id")
        if f.equipo.marca_id is None and not f.equipo.marca_nueva:
            raise ReglaNegocioError(
                "Elige la marca o escribe una nueva.", "MARCA_REQUERIDA", "equipo.marca_id"
            )
        if f.equipo.marca_id is not None and await self.catalogos.marca(f.equipo.marca_id) is None:
            raise ReglaNegocioError("Elige una marca válida.", "MARCA_INVALIDA", "equipo.marca_id")
        await self._validar_danio(f, tipo.tdi_id)
        # El ingreso lo registra un tecnico con la especialidad del equipo, y queda como responsable (v1.12)
        if not await self.usuarios.tiene_especialidad(actor.id, tipo.tdi_id):
            raise ReglaNegocioError(
                "No tienes la especialidad de este tipo de equipo. "
                "El ingreso debe hacerlo un técnico con esa especialidad.",
                "INGRESO_REQUIERE_ESPECIALIDAD",
                "recepcion.tecnico_id",
            )
        tecnico = await self.usuarios.por_id(f.recepcion.tecnico_id)
        if (
            tecnico is None
            or not await self.usuarios.tiene_especialidad(tecnico.usr_id, tipo.tdi_id)
            or (tecnico.usr_estado != "ACTIVO")
        ):
            raise ReglaNegocioError(
                "El técnico responsable debe estar activo y tener la especialidad del equipo.",
                "TECNICO_NO_VALIDO",
                "recepcion.tecnico_id",
            )
        # Quien registra queda como responsable
        if tecnico.usr_id != actor.id:
            raise ReglaNegocioError(
                "Tienes la especialidad de este equipo, así que quedas como técnico responsable.",
                "RESPONSABLE_DEBE_SER_QUIEN_REGISTRA",
                "recepcion.tecnico_id",
            )
        if sorted(foto.posicion for foto in f.fotos) != sorted(ZONAS_FOTO):
            raise ReglaNegocioError(
                "Agrega las 3 fotos: " + ", ".join(ZONAS_FOTO.values()).lower() + ".",
                "FOTOS_INCOMPLETAS",
                "fotos",
            )
        for foto in f.fotos:
            if not await self.a.almacenamiento.existe(foto.clave):
                raise ReglaNegocioError(
                    "Una de las fotos ya no está disponible; súbela otra vez.", "FOTO_PERDIDA", "fotos"
                )

    async def _validar_danio(self, f: FormularioIngreso, tdi_id: int) -> None:
        """El danio reportado sale del catalogo del tipo de equipo o se escribe si no esta en la lista."""
        if f.recepcion.danio_id is not None:
            danio = await self.catalogos.danio(f.recepcion.danio_id)
            if danio is None or danio.tdi_id != tdi_id:
                raise ReglaNegocioError(
                    "Elige un daño de la lista de este tipo de equipo.",
                    "DANIO_INVALIDO",
                    "recepcion.danio_id",
                )
        elif not f.recepcion.danio_otro:
            raise ReglaNegocioError(
                "Elige el daño reportado o escríbelo si no está en la lista.",
                "DANIO_REQUERIDO",
                "recepcion.danio_id",
            )

    async def _danio_reportado(self, f: FormularioIngreso) -> tuple[int | None, str | None]:
        """(id del catalogo, texto). El texto se guarda siempre para conservar lo que vio el cliente."""
        if f.recepcion.danio_id is not None:
            danio = await self.catalogos.danio(f.recepcion.danio_id)
            if danio is not None:
                return danio.cda_id, danio.cda_nombre
        return None, f.recepcion.danio_otro

    def _propia(self, confirmacion: ConfirmacionIngreso | None, actor: Actor) -> ConfirmacionIngreso:
        if confirmacion is None:
            raise NoEncontradoError("No encontramos esa confirmación.")
        if confirmacion.usr_id != actor.id:
            raise PermisoError("Esta confirmación es de otro técnico.")
        return confirmacion

    # ----- Confirmacion -----

    async def crear_confirmacion(self, formulario: FormularioIngreso, actor: Actor) -> ConfirmacionSalida:
        await self._validar_formulario(formulario, actor)
        terminos = await self.catalogos.terminos_vigentes()
        confirmacion = ConfirmacionIngreso(
            usr_id=actor.id,
            tyc_id=terminos.tyc_id,
            cin_correo_destino=formulario.cliente.correo.lower(),
            cin_datos_formulario=formulario.model_dump(mode="json"),
            cin_hash_token="",
            cin_fecha_envio=ahora(),
            cin_fecha_expiracion=ahora(),
        )
        token = await self._renovar_token(confirmacion)
        await self.confirmaciones.agregar(confirmacion)
        await self._enviar_correo(confirmacion, token)
        return await self.salida(confirmacion)

    async def registrar_presencial(
        self, entrada: IngresoPresencialEntrada, actor: Actor
    ) -> IngresoPresencialSalida:
        """v1.8: el cliente acepta los terminos en el local; se guarda el ticket y se le envia una copia."""
        if not entrada.acepta_terminos:
            raise ValidacionError(
                "Marca que el cliente aceptó los términos y condiciones en el local.",
                "TERMINOS_NO_ACEPTADOS",
                "acepta_terminos",
            )
        formulario = entrada.formulario
        await self._validar_formulario(formulario, actor)
        terminos = await self.catalogos.terminos_vigentes()
        momento = ahora()
        # Aceptacion presencial: sin IP ni enlace; el tecnico que registra es quien la marco (USR_ID)
        confirmacion = await self.confirmaciones.agregar(
            ConfirmacionIngreso(
                usr_id=actor.id,
                tyc_id=terminos.tyc_id,
                cin_correo_destino=formulario.cliente.correo.lower(),
                cin_datos_formulario=formulario.model_dump(mode="json"),
                cin_hash_token=hash_token(generar_token_confirmacion()),
                cin_estado_confirmacion=EstadoConfirmacion.ACEPTADA,
                cin_fecha_envio=momento,
                cin_fecha_expiracion=momento + timedelta(seconds=1),
                cin_fecha_aceptacion=momento,
            )
        )
        ticket = await self.guardar_ticket(confirmacion.cin_id, actor)
        aviso = await self._enviar_correo(confirmacion, "")
        return IngresoPresencialSalida(
            codigo=ticket.tkt_codigo_seguimiento,
            correo=confirmacion.cin_correo_destino,
            envio_estado=aviso.ncl_estado_envio,
        )

    async def _renovar_token(self, confirmacion: ConfirmacionIngreso) -> str:
        cfg = await self.catalogos.configuracion()
        token = generar_token_confirmacion()
        momento = ahora()
        confirmacion.cin_hash_token = hash_token(token)
        confirmacion.cin_fecha_envio = momento
        confirmacion.cin_fecha_expiracion = momento + timedelta(hours=cfg.cfg_horas_expiracion_cin)
        confirmacion.cin_estado_confirmacion = EstadoConfirmacion.PENDIENTE
        return token

    async def _contexto_confirmacion(self, confirmacion: ConfirmacionIngreso, token: str) -> ContextoMensaje:
        cfg = await self.catalogos.configuracion()
        terminos = await self.catalogos.terminos(confirmacion.tyc_id)
        datos = FormularioIngreso.model_validate(confirmacion.cin_datos_formulario)
        c = contexto_base(cfg, self.a.configuracion.app_url_publica, datos.cliente.nombre_completo)
        c.token, c.fecha_expiracion = token, formatear_fecha_hora(confirmacion.cin_fecha_expiracion)
        c.terminos = terminos.tyc_contenido if terminos else ""
        c.secciones = await self._secciones_formulario(datos)
        return c

    async def _secciones_formulario(self, f: FormularioIngreso) -> list[tuple[str, list[tuple[str, str]]]]:
        tipo = await self.catalogos.tipo(f.equipo.tipo_id)
        marca = await self.catalogos.marca(f.equipo.marca_id) if f.equipo.marca_id else None
        tecnico = await self.usuarios.por_id(f.recepcion.tecnico_id)
        return [
            (
                "Tus datos",
                [
                    ("Nombre", f.cliente.nombre_completo),
                    ("Correo", f.cliente.correo),
                ],
            ),
            (
                "Tu equipo",
                [
                    ("Tipo", tipo.tdi_nombre if tipo else ""),
                    ("Marca", marca.mar_nombre if marca else (f.equipo.marca_nueva or "")),
                    ("Modelo", f.equipo.modelo or "No indicado"),
                    ("Color", f.equipo.color or "No indicado"),
                    ("Serial", f.equipo.numero_serie or "No registrado"),
                ],
            ),
            (
                "Lo que nos contaste",
                [
                    ("Daño reportado", (await self._danio_reportado(f))[1] or "No indicado"),
                    ("Síntomas", f.recepcion.sintomas),
                    ("Estado físico", f.recepcion.condicion or "Sin observaciones"),
                    ("Accesorios", f.recepcion.accesorios or "Ninguno"),
                    ("Técnico responsable", tecnico.nombre_corto if tecnico else ""),
                ],
            ),
        ]

    async def _enviar_correo(self, confirmacion: ConfirmacionIngreso, token: str) -> NotificacionCliente:
        """El correo de confirmacion lleva el token en claro, asi que se envia en la misma peticion."""
        aviso = await self.notificaciones.agregar(
            NotificacionCliente(
                cin_id=confirmacion.cin_id,
                ncl_canal=CanalNotificacion.CORREO,
                ncl_tipo=TipoNotificacionCliente.CONFIRMACION_INGRESO,
                ncl_destinatario=confirmacion.cin_correo_destino,
            )
        )
        mensaje = construir_mensaje(
            TipoNotificacionCliente.CONFIRMACION_INGRESO,
            CanalNotificacion.CORREO,
            await self._contexto_confirmacion(confirmacion, token),
        )
        aviso.ncl_intentos = 1
        try:
            proveedor = self.a.canales[CanalNotificacion.CORREO]
            aviso.ncl_id_mensaje_proveedor = await proveedor.enviar(confirmacion.cin_correo_destino, mensaje)
            aviso.ncl_estado_envio, aviso.ncl_fecha_envio = EstadoEnvio.ENVIADO, ahora()
        except ErrorEnvio as error:
            aviso.ncl_estado_envio, aviso.ncl_mensaje_error = EstadoEnvio.FALLIDO, str(error)
        await self.s.flush()
        return aviso

    async def salida(self, confirmacion: ConfirmacionIngreso) -> ConfirmacionSalida:
        aviso = await self.notificaciones.de_confirmacion(confirmacion.cin_id)
        codigo = None
        if confirmacion.tkt_id:
            ticket = await self.tickets.por_id(confirmacion.tkt_id)
            codigo = ticket.tkt_codigo_seguimiento if ticket else None
        return ConfirmacionSalida(
            id=confirmacion.cin_id,
            estado=confirmacion.cin_estado_confirmacion,
            correo=confirmacion.cin_correo_destino,
            fecha_envio=confirmacion.cin_fecha_envio,
            fecha_expiracion=confirmacion.cin_fecha_expiracion,
            fecha_aceptacion=confirmacion.cin_fecha_aceptacion,
            envio_estado=aviso.ncl_estado_envio if aviso else None,
            envio_error=aviso.ncl_mensaje_error if aviso else None,
            formulario=FormularioIngreso.model_validate(confirmacion.cin_datos_formulario),
            codigo_ticket=codigo,
        )

    async def obtener(self, cin_id: int, actor: Actor) -> ConfirmacionSalida:
        confirmacion = self._propia(await self.confirmaciones.por_id(cin_id), actor)
        self._expirar_si_vencio(confirmacion)
        return await self.salida(confirmacion)

    @staticmethod
    def _expirar_si_vencio(confirmacion: ConfirmacionIngreso) -> None:
        if (
            confirmacion.cin_estado_confirmacion == EstadoConfirmacion.PENDIENTE
            and confirmacion.cin_fecha_expiracion <= ahora()
        ):
            confirmacion.cin_estado_confirmacion = EstadoConfirmacion.EXPIRADA

    async def reenviar(self, cin_id: int, actor: Actor) -> ConfirmacionSalida:
        confirmacion = self._propia(await self.confirmaciones.por_id(cin_id, bloquear=True), actor)
        if confirmacion.cin_estado_confirmacion == EstadoConfirmacion.ACEPTADA:
            raise ReglaNegocioError("El cliente ya aceptó este ingreso.", "CONFIRMACION_ACEPTADA")
        token = await self._renovar_token(confirmacion)
        await self.s.flush()
        await self._enviar_correo(confirmacion, token)
        return await self.salida(confirmacion)

    async def anular(self, cin_id: int, actor: Actor) -> ConfirmacionSalida:
        confirmacion = self._propia(await self.confirmaciones.por_id(cin_id, bloquear=True), actor)
        if confirmacion.cin_estado_confirmacion == EstadoConfirmacion.ACEPTADA:
            raise ReglaNegocioError("El cliente ya aceptó; guarda el ingreso.", "CONFIRMACION_ACEPTADA")
        confirmacion.cin_estado_confirmacion = EstadoConfirmacion.ANULADA
        return await self.salida(confirmacion)

    # ----- Guardar ingreso (una sola transaccion) -----

    async def guardar_ticket(self, cin_id: int, actor: Actor) -> Ticket:
        confirmacion = self._propia(await self.confirmaciones.por_id(cin_id, bloquear=True), actor)
        if confirmacion.tkt_id is not None:
            raise ReglaNegocioError("Este ingreso ya se guardó.", "INGRESO_GUARDADO")
        if (
            confirmacion.cin_estado_confirmacion != EstadoConfirmacion.ACEPTADA
            or confirmacion.cin_fecha_aceptacion is None
        ):
            raise ReglaNegocioError("El cliente todavía no aceptó el ingreso.", "CONFIRMACION_PENDIENTE")
        f = FormularioIngreso.model_validate(confirmacion.cin_datos_formulario)
        cliente = await self._cliente(f, confirmacion)
        dispositivo = await self._dispositivo(f)
        cda_id, danio_texto = await self._danio_reportado(f)
        danio = await self.catalogos.danio(cda_id) if cda_id is not None else None
        if danio is not None and danio.tdi_id != dispositivo.tdi_id:
            # Serial ya registrado con otro tipo de equipo: se conserva el texto sin el vinculo (DG030)
            cda_id = None
        ticket = await self.tickets.agregar(
            Ticket(
                tkt_codigo_seguimiento=await self._codigo_unico(),
                cli_id=cliente.cli_id,
                dis_id=dispositivo.dis_id,
                usr_id_tecnico=f.recepcion.tecnico_id,
                usr_id_registra=actor.id,
                tkt_sintomas_reportados=f.recepcion.sintomas,
                tkt_condicion_recepcion=f.recepcion.condicion,
                tkt_accesorios_recibidos=f.recepcion.accesorios,
                cda_id=cda_id,
                tkt_danio_reportado=danio_texto,
            )
        )
        await HistorialRepositorio(self.s).registrar(ticket.tkt_id, EstadoReparacion.RECIBIDO, actor.id)
        await self._mover_fotos(ticket, f, actor)
        await self._crear_fechas(ticket)
        confirmacion.tkt_id = ticket.tkt_id
        await self._avisar_ingreso(ticket, f, actor)
        return ticket

    async def _cliente(self, f: FormularioIngreso, confirmacion: ConfirmacionIngreso) -> Cliente:
        """RN-09: se reutiliza por cedula o RUC; si no, por telefono + correo."""
        datos = f.cliente
        cliente = (
            await self.clientes.por_identificacion(datos.identificacion) if datos.identificacion else None
        )
        if cliente is None:
            cliente = await self.clientes.por_telefono_y_correo(datos.telefono, datos.correo)
        assert confirmacion.cin_fecha_aceptacion is not None
        if cliente is None:
            return await self.clientes.agregar(
                Cliente(
                    cli_nombre_completo=datos.nombre_completo,
                    cli_telefono=datos.telefono,
                    cli_correo=datos.correo.lower(),
                    cli_identificacion=datos.identificacion,
                    cli_fecha_consentimiento=confirmacion.cin_fecha_aceptacion,
                )
            )
        cliente.cli_nombre_completo, cliente.cli_telefono = datos.nombre_completo, datos.telefono
        cliente.cli_correo = datos.correo.lower()
        cliente.cli_identificacion = datos.identificacion or cliente.cli_identificacion
        cliente.cli_fecha_consentimiento = confirmacion.cin_fecha_aceptacion
        await self.s.flush()
        return cliente

    async def _marca(self, f: FormularioIngreso) -> Marca:
        if f.equipo.marca_id is not None:
            marca = await self.catalogos.marca(f.equipo.marca_id)
            if marca is not None:
                return marca
        nombre = f.equipo.marca_nueva or ""
        return await self.catalogos.marca_por_nombre(nombre) or await self.catalogos.crear_marca(nombre)

    async def _dispositivo(self, f: FormularioIngreso) -> Dispositivo:
        """RN-10: se reutiliza por numero de serie; sin serial se crea uno nuevo."""
        marca = await self._marca(f)
        serial = f.equipo.numero_serie
        existente = await self.dispositivos.por_serial(serial, bloquear=True) if serial else None
        if existente is not None:
            existente.dis_modelo = f.equipo.modelo or existente.dis_modelo
            existente.dis_color = f.equipo.color or existente.dis_color
            await self.s.flush()
            return existente
        return await self.dispositivos.agregar(
            Dispositivo(
                tdi_id=f.equipo.tipo_id,
                mar_id=marca.mar_id,
                dis_modelo=f.equipo.modelo,
                dis_color=f.equipo.color,
                dis_numero_serie=serial.upper() if serial else None,
            )
        )

    async def _codigo_unico(self) -> str:
        for _ in range(REINTENTOS_CODIGO):
            codigo = generar_codigo_seguimiento()
            if not await self.tickets.codigo_existe(codigo):
                return codigo
        raise ReglaNegocioError(
            "No se pudo generar un código único; intenta de nuevo.", "CODIGO_NO_DISPONIBLE"
        )

    async def _mover_fotos(self, ticket: Ticket, f: FormularioIngreso, actor: Actor) -> None:
        imagenes = ImagenesRepositorio(self.s)
        for foto in f.fotos:
            contenido = await self.a.almacenamiento.leer(foto.clave)
            _, mime, _ = preparar_imagen(contenido)
            clave = await self.a.almacenamiento.mover(foto.clave, f"tickets/{ticket.tkt_codigo_seguimiento}")
            await imagenes.agregar(
                ImagenTicket(
                    tkt_id=ticket.tkt_id,
                    usr_id=actor.id,
                    img_posicion=foto.posicion,
                    img_clave_almacenamiento=clave,
                    img_tipo_mime=mime,
                    img_tamano_bytes=len(contenido),
                    img_zona_equipo=ZONAS_FOTO[foto.posicion],
                )
            )

    async def _crear_fechas(self, ticket: Ticket) -> None:
        fechas = calcular_fechas_estimadas(ticket.tkt_fecha_creacion)
        await FechasEstimadasRepositorio(self.s).guardar(
            ticket.tkt_id, {EstadoReparacion(k): v for k, v in fechas.items()}, None
        )

    async def _avisar_ingreso(self, ticket: Ticket, f: FormularioIngreso, actor: Actor) -> None:
        await self.s.refresh(ticket, ["cliente", "dispositivo", "tecnico"])
        await self.avisos.encolar(
            ticket,
            TipoNotificacionCliente.ORDEN_SERVICIO,
            (CanalNotificacion.WHATSAPP, CanalNotificacion.CORREO),
        )
        await self.avisos.avisar_administradores(ticket.tkt_id, TipoNotificacionUsuario.TICKET_CREADO)
        if f.recepcion.tecnico_id != actor.id:
            await self.avisos.avisar_usuario(
                f.recepcion.tecnico_id, ticket.tkt_id, TipoNotificacionUsuario.TICKET_ASIGNADO
            )


__all__ = ["IngresoServicio", "enmascarar_serial"]
