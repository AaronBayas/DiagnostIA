"""DTO de acceso, perfil y tecnicos."""

from pydantic import EmailStr, Field, field_validator, model_validator

from app.core.seguridad import contrasena_cumple_politica
from app.domain.enums import EstadoRegistro, RolUsuario
from app.schemas.comun import Dto, NombreOpcional, NombrePersona, TipoSalida

MENSAJE_POLITICA = "La contraseña necesita al menos 8 caracteres, una letra y un número."


class LoginEntrada(Dto):
    usuario: str = Field(min_length=1, max_length=50)
    contrasena: str = Field(min_length=1, max_length=200)


class UsuarioActualSalida(Dto):
    id: int
    usuario: str
    nombres: str
    primer_apellido: str
    segundo_apellido: str | None
    nombre_completo: str
    correo: str
    rol: RolUsuario
    foto_url: str | None
    debe_cambiar_contrasena: bool
    especialidades: list[TipoSalida]


class NuevaContrasenaEntrada(Dto):
    nueva: str = Field(max_length=200)
    confirmacion: str = Field(max_length=200)

    @field_validator("nueva")
    @classmethod
    def _politica(cls, valor: str) -> str:
        if not contrasena_cumple_politica(valor):
            raise ValueError(MENSAJE_POLITICA)
        return valor

    @model_validator(mode="after")
    def _coinciden(self) -> "NuevaContrasenaEntrada":
        if self.nueva != self.confirmacion:
            raise ValueError("Las contraseñas no coinciden.")
        return self


class CambioContrasenaEntrada(NuevaContrasenaEntrada):
    actual: str | None = Field(default=None, max_length=200)


class SolicitudRecuperacionEntrada(Dto):
    """Usuario o correo de la cuenta."""

    identificador: str = Field(min_length=1, max_length=255)


class TokenRecuperacionEntrada(Dto):
    token: str = Field(min_length=20, max_length=2000)


class RestablecerContrasenaEntrada(NuevaContrasenaEntrada):
    token: str = Field(min_length=20, max_length=2000)


class RecuperacionSalida(Dto):
    nombres: str
    usuario: str


class PerfilEntrada(Dto):
    nombres: NombrePersona = Field(min_length=2, max_length=100)
    primer_apellido: NombrePersona = Field(min_length=2, max_length=60)
    segundo_apellido: NombreOpcional = Field(default=None, max_length=60)
    correo: EmailStr


class TecnicoEntrada(PerfilEntrada):
    especialidades: list[int] = Field(min_length=1)

    @field_validator("especialidades")
    @classmethod
    def _unicas(cls, valor: list[int]) -> list[int]:
        if not valor:
            raise ValueError("Elige al menos una especialidad.")
        return sorted(set(valor))


class TecnicoSalida(Dto):
    id: int
    usuario: str
    nombres: str
    primer_apellido: str
    segundo_apellido: str | None
    nombre_completo: str
    correo: str
    foto_url: str | None
    especialidades: list[TipoSalida]
    tickets_activos: int
    estado: EstadoRegistro


class TecnicoCreadoSalida(Dto):
    tecnico: TecnicoSalida
    contrasena_provisional: str
    correo_enviado: bool


class EstadoTecnicoEntrada(Dto):
    estado: EstadoRegistro


class TecnicoDisponibleSalida(Dto):
    id: int
    nombre: str
    tickets_activos: int
    es_usted: bool
