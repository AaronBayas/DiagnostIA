"""Casos de uso de acceso: iniciar sesion, cambiar contrasena, perfil (CU-01, CU-13)."""

from datetime import timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from app.adapters.storage.almacenamiento import Almacenamiento, preparar_imagen
from app.core.config import MAX_INTENTOS_LOGIN, MINUTOS_BLOQUEO_LOGIN
from app.core.errores import (
    DemasiadosIntentosError,
    NoAutenticadoError,
    PermisoError,
    ReglaNegocioError,
)
from app.core.reloj import ahora
from app.core.seguridad import hashear_contrasena, verificar_contrasena
from app.domain.enums import EstadoRegistro
from app.models import Usuario
from app.repositories.usuarios import UsuariosRepositorio
from app.schemas.auth import CambioContrasenaEntrada, PerfilEntrada, UsuarioActualSalida
from app.services.mapeo import tipo_salida, url_foto_usuario

MENSAJE_CREDENCIALES = "Usuario o contraseña incorrectos"
MENSAJE_DESACTIVADA = "Tu cuenta está desactivada. Contacta al administrador"


class AuthServicio:
    def __init__(self, sesion: AsyncSession) -> None:
        self.usuarios = UsuariosRepositorio(sesion)

    async def iniciar_sesion(self, nombre_usuario: str, contrasena: str) -> Usuario:
        usuario = await self.usuarios.por_nombre_usuario(nombre_usuario.strip())
        if usuario is None or usuario.usr_estado == EstadoRegistro.ELIMINADO:
            raise NoAutenticadoError(MENSAJE_CREDENCIALES, "CREDENCIALES_INVALIDAS")
        self._verificar_bloqueo(usuario)
        if not verificar_contrasena(contrasena, usuario.usr_hash_contrasena):
            self._registrar_fallo(usuario)
            if usuario.bloqueado(ahora()):
                self._verificar_bloqueo(usuario, confirmar=True)
            raise NoAutenticadoError(MENSAJE_CREDENCIALES, "CREDENCIALES_INVALIDAS", confirmar=True)
        if usuario.usr_estado != EstadoRegistro.ACTIVO:
            raise PermisoError(MENSAJE_DESACTIVADA, "CUENTA_DESACTIVADA")
        usuario.usr_intentos_fallidos = 0
        usuario.usr_bloqueado_hasta = None
        usuario.usr_ultimo_acceso = ahora()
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

    async def cambiar_contrasena(self, usuario: Usuario, entrada: CambioContrasenaEntrada) -> Usuario:
        if not usuario.usr_debe_cambiar_contrasena and not verificar_contrasena(
            entrada.actual or "", usuario.usr_hash_contrasena
        ):
            raise ReglaNegocioError("La contraseña actual no es correcta.", "CONTRASENA_ACTUAL", "actual")
        if verificar_contrasena(entrada.nueva, usuario.usr_hash_contrasena):
            raise ReglaNegocioError(
                "La nueva contraseña debe ser distinta de la actual.", "CONTRASENA_REPETIDA", "nueva"
            )
        usuario.usr_hash_contrasena = hashear_contrasena(entrada.nueva)
        usuario.usr_debe_cambiar_contrasena = False
        usuario.usr_fecha_cambio_contrasena = ahora()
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
