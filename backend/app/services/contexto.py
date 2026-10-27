"""Contexto de la peticion: usuario autenticado y adaptadores inyectados."""

from dataclasses import dataclass

from app.adapters.ai.puerto import DiagnosticoIAPuerto
from app.adapters.messaging.puerto import CanalMensajes
from app.adapters.pdf.generador import GeneradorPDF
from app.adapters.storage.almacenamiento import Almacenamiento
from app.core.config import Configuracion
from app.domain.enums import CanalNotificacion, RolUsuario
from app.models import Usuario


@dataclass(frozen=True)
class Adaptadores:
    configuracion: Configuracion
    ia: DiagnosticoIAPuerto
    canales: dict[CanalNotificacion, CanalMensajes]
    almacenamiento: Almacenamiento
    pdf: GeneradorPDF


@dataclass(frozen=True)
class Actor:
    usuario: Usuario

    @property
    def id(self) -> int:
        return self.usuario.usr_id

    @property
    def es_admin(self) -> bool:
        return self.usuario.usr_rol == RolUsuario.ADMINISTRADOR
