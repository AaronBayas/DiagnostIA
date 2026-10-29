"""Casos de uso de acceso: iniciar sesion, cambiar y recuperar contrasena, perfil (CU-01, CU-13)."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.messaging.plantillas import (
    ContrasenaCambiada,
    CuentaBloqueada,
    NuevoInicioSesion,
    PlantillaMensaje,
    RecuperacionContrasena,
)
from app.adapters.storage.almacenamiento import Almacenamiento, preparar_imagen
from app.core.config import (
    MAX_INTENTOS_LOGIN,
    MINUTOS_BLOQUEO_LOGIN,
    MINUTOS_ENLACE_RECUPERACION,
    MINUTOS_ENTRE_RECUPERACIONES,
)
from app.core.errores import (
    DemasiadosIntentosError,
    NoAutenticadoError,
    PermisoError,
    ReglaNegocioError,
)
from app.core.reloj import ahora, formatear_fecha_hora
from app.core.seguridad import crear_jwt, hashear_contrasena, leer_jwt, sello_contrasena, verificar_contrasena
from app.domain.enums import EstadoRegistro
from app.models import Usuario
from app.repositories.usuarios import UsuariosRepositorio
from app.schemas.auth import (
    CambioContrasenaEntrada,
    NuevaContrasenaEntrada,
    PerfilEntrada,
    UsuarioActualSalida,
)
from app.services.alertas import AlertasServicio, Origen
from app.services.mapeo import tipo_salida, url_foto_usuario

MENSAJE_CREDENCIALES = "Usuario o contraseña incorrectos"
MENSAJE_DESACTIVADA = "Tu cuenta está desactivada. Contacta al administrador"
MENSAJE_ENLACE_INVALIDO = "Este enlace venció o ya se usó. Pide uno nuevo."
TIPO_TOKEN_RECUPERACION = "recuperacion"  # noqa: S105 (tipo de JWT, no es una clave)
ORIGEN_DESCONOCIDO = Origen("Desconocida", "Desconocido")


class AuthServicio:
    def __init__(self, sesion: AsyncSession, alertas: AlertasServicio | None = None) -> None:
        """Sin `alertas` (pruebas unitarias) no se envian correos de seguridad."""
        self.usuarios = UsuariosRepositorio(sesion)
        self.alertas = alertas

    async def _alertar(
        self, usuario: Usuario, plantilla: PlantillaMensaje, origen: Origen, token: str = "", vence: str = ""
    ) -> None:
        if self.alertas is not None:
            await self.alertas.enviar(usuario, plantilla, origen, token, vence)

    async def iniciar_sesion(
        self, nombre_usuario: str, contrasena: str, origen: Origen = ORIGEN_DESCONOCIDO
    ) -> Usuario:
        usuario = await self.usuarios.por_nombre_usuario(nombre_usuario.strip())
        if usuario is None or usuario.usr_estado == EstadoRegistro.ELIMINADO:
            raise NoAutenticadoError(MENSAJE_CREDENCIALES, "CREDENCIALES_INVALIDAS")
        self._verificar_bloqueo(usuario)
        if not verificar_contrasena(contrasena, usuario.usr_hash_contrasena):
            self._registrar_fallo(usuario)
            if usuario.bloqueado(ahora()):
                # Se acaba de bloquear: _verificar_bloqueo ya habria cortado si lo estaba antes
                if usuario.usr_estado == EstadoRegistro.ACTIVO:
                    await self._alertar(usuario, CuentaBloqueada(), origen)
                self._verificar_bloqueo(usuario, confirmar=True)
            raise NoAutenticadoError(MENSAJE_CREDENCIALES, "CREDENCIALES_INVALIDAS", confirmar=True)
        if usuario.usr_estado != EstadoRegistro.ACTIVO:
            raise PermisoError(MENSAJE_DESACTIVADA, "CUENTA_DESACTIVADA")
        # El primer acceso registrado no se avisa: no hay con que compararlo
        equipo_nuevo = usuario.usr_ultimo_navegador is not None and (
            usuario.usr_ultima_ip != origen.ip or usuario.usr_ultimo_navegador != origen.navegador
        )
        usuario.usr_intentos_fallidos = 0
        usuario.usr_bloqueado_hasta = None
        usuario.usr_ultimo_acceso = ahora()
        usuario.usr_ultima_ip, usuario.usr_ultimo_navegador = origen.ip, origen.navegador
        if equipo_nuevo:
            await self._alertar(usuario, NuevoInicioSesion(), origen)
        return usuario

    def _verificar_bloqueo(self, usuario: Usuario, confirmar: bool = False) -> None:
        momento = ahora()
        if usuario.bloqueado(momento):
            assert usuario.usr_bloqueado_hasta is not None
            segundos = int((usuario.usr_bloqueado_hasta - momento).total_seconds()) + 1
            raise DemasiadosIntentosError(
                "Bloqueamos el acceso por 15 minutos tras 5 intentos fallidos.",
                segundos,
                "CUENTA_BLOQUEADA",
                confirmar=confirmar,
            )

    def _registrar_fallo(self, usuario: Usuario) -> None:
        """RN-03: al quinto fallo seguido se bloquea 15 minutos."""
        if usuario.usr_bloqueado_hasta is not None:
            usuario.usr_intentos_fallidos = 0
            usuario.usr_bloqueado_hasta = None
        usuario.usr_intentos_fallidos += 1
        if usuario.usr_intentos_fallidos >= MAX_INTENTOS_LOGIN:
            usuario.usr_bloqueado_hasta = ahora() + timedelta(minutes=MINUTOS_BLOQUEO_LOGIN)

    async def cambiar_contrasena(
        self, usuario: Usuario, entrada: CambioContrasenaEntrada, origen: Origen = ORIGEN_DESCONOCIDO
    ) -> Usuario:
        provisional = usuario.usr_debe_cambiar_contrasena
        if not provisional and not verificar_contrasena(entrada.actual or "", usuario.usr_hash_contrasena):
            raise ReglaNegocioError("La contraseña actual no es correcta.", "CONTRASENA_ACTUAL", "actual")
        self._fijar_contrasena(usuario, entrada)
        # Reemplazar la provisional es el paso esperado del primer ingreso; no se avisa
        if not provisional:
            await self._alertar(usuario, ContrasenaCambiada(), origen)
        return usuario

    def _fijar_contrasena(self, usuario: Usuario, entrada: NuevaContrasenaEntrada) -> None:
        """El nuevo sello de la fecha de cambio revoca las sesiones y los enlaces de recuperacion previos."""
        if verificar_contrasena(entrada.nueva, usuario.usr_hash_contrasena):
            raise ReglaNegocioError(
                "La nueva contraseña debe ser distinta de la actual.", "CONTRASENA_REPETIDA", "nueva"
            )
        usuario.usr_hash_contrasena = hashear_contrasena(entrada.nueva)
        usuario.usr_debe_cambiar_contrasena = False
        usuario.usr_fecha_cambio_contrasena = ahora()

    # ----- Recuperacion de contrasena por correo -----

    async def solicitar_recuperacion(self, identificador: str, origen: Origen) -> None:
        """Siempre responde igual, exista o no la cuenta, para no revelar que usuarios o correos existen."""
        identificador = identificador.strip()
        usuario = await self.usuarios.por_nombre_usuario(identificador)
        if usuario is None and "@" in identificador:
            usuario = await self.usuarios.por_correo(identificador)
        if usuario is None or usuario.usr_estado != EstadoRegistro.ACTIVO:
            return
        momento = ahora()
        ultima = usuario.usr_fecha_solicitud_recuperacion
        if ultima is not None and momento - ultima < timedelta(minutes=MINUTOS_ENTRE_RECUPERACIONES):
            return
        usuario.usr_fecha_solicitud_recuperacion = momento
        duracion = timedelta(minutes=MINUTOS_ENLACE_RECUPERACION)
        token = crear_jwt(
            {
                "tipo": TIPO_TOKEN_RECUPERACION,
                "sub": str(usuario.usr_id),
                "sello": sello_contrasena(usuario.usr_fecha_cambio_contrasena),
            },
            duracion,
        )
        await self._alertar(
            usuario,
            RecuperacionContrasena(),
            origen,
            token=token,
            vence=formatear_fecha_hora(momento + duracion),
        )

    async def usuario_de_recuperacion(self, token: str) -> Usuario:
        """El enlace es de un solo uso: al cambiar la contrasena cambia el sello y deja de servir."""
        carga = leer_jwt(token, TIPO_TOKEN_RECUPERACION)
        usuario = await self.usuarios.por_id(int(carga["sub"])) if carga else None
        if (
            carga is None
            or usuario is None
            or usuario.usr_estado != EstadoRegistro.ACTIVO
            or carga.get("sello") != sello_contrasena(usuario.usr_fecha_cambio_contrasena)
        ):
            raise ReglaNegocioError(MENSAJE_ENLACE_INVALIDO, "ENLACE_INVALIDO")
        return usuario

    async def restablecer_contrasena(
        self, token: str, entrada: NuevaContrasenaEntrada, origen: Origen
    ) -> Usuario:
        usuario = await self.usuarios.por_id_bloqueado((await self.usuario_de_recuperacion(token)).usr_id)
        assert usuario is not None
        self._fijar_contrasena(usuario, entrada)
        # Quien controla el correo demostro ser el dueno de la cuenta: se levanta el bloqueo por intentos
        usuario.usr_intentos_fallidos = 0
        usuario.usr_bloqueado_hasta = None
        await self._alertar(usuario, ContrasenaCambiada(), origen)
        return usuario

    async def usuario_actual(self, usuario: Usuario) -> UsuarioActualSalida:
        especialidades = await self.usuarios.especialidades(usuario.usr_id)
        return UsuarioActualSalida(
            id=usuario.usr_id,
            usuario=usuario.usr_nombre_usuario,
            nombres=usuario.usr_nombres,
            primer_apellido=usuario.usr_primer_apellido,
            segundo_apellido=usuario.usr_segundo_apellido,
            nombre_completo=usuario.nombre_completo,
            correo=usuario.usr_correo,
            rol=usuario.usr_rol,
            foto_url=url_foto_usuario(usuario),
            debe_cambiar_contrasena=usuario.usr_debe_cambiar_contrasena,
            especialidades=[tipo_salida(t) for t in especialidades],
        )

    async def actualizar_perfil(self, usuario: Usuario, entrada: PerfilEntrada) -> Usuario:
        if await self.usuarios.correo_en_uso(entrada.correo, usuario.usr_id):
            raise ReglaNegocioError("Ese correo ya está registrado.", "CORREO_REPETIDO", "correo")
        usuario.usr_nombres = entrada.nombres
        usuario.usr_primer_apellido = entrada.primer_apellido
        usuario.usr_segundo_apellido = entrada.segundo_apellido
        usuario.usr_correo = entrada.correo.lower()
        return usuario

    @staticmethod
    async def guardar_foto(usuario: Usuario, contenido: bytes, almacenamiento: Almacenamiento) -> Usuario:
        datos, _, extension = preparar_imagen(contenido)
        usuario.usr_foto_clave = await almacenamiento.guardar("usuarios", datos, extension)
        return usuario
