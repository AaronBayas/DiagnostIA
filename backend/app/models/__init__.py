"""Modelos ORM, uno por tabla (22 tablas de la seccion 8 mas el catalogo de danios)."""

from app.models.his_estados_ticket import HistorialEstado
from app.models.his_intentos_acceso import IntentoAcceso
from app.models.mae_catalogo_danios import CatalogoDanio
from app.models.mae_clientes import Cliente
from app.models.mae_configuracion_taller import ConfiguracionTaller
from app.models.mae_dispositivos import Dispositivo
from app.models.mae_marcas import Marca
from app.models.mae_terminos_condiciones import TerminosCondiciones
from app.models.mae_tipos_dispositivo import TipoDispositivo
from app.models.mae_usuarios import Usuario
from app.models.mae_usuarios_especialidades import UsuarioEspecialidad
from app.models.tra_archivos_almacenamiento import ArchivoAlmacenamiento
from app.models.tra_confirmaciones_ingreso import ConfirmacionIngreso
from app.models.tra_diagnosticos_finales import DiagnosticoFinal
from app.models.tra_diagnosticos_ia import DiagnosticoIA
from app.models.tra_diagnosticos_ia_imagenes import DiagnosticoIAImagen
from app.models.tra_fechas_estimadas import FechaEstimada
from app.models.tra_imagenes_ticket import ImagenTicket
from app.models.tra_notificaciones_cliente import NotificacionCliente
from app.models.tra_notificaciones_usuario import NotificacionUsuario
from app.models.tra_ordenes_trabajo import OrdenTrabajo
from app.models.tra_ordenes_trabajo_detalle import LineaOrdenTrabajo
from app.models.tra_referencias_diagnostico import ReferenciaDiagnostico
from app.models.tra_tickets_servicio import Ticket

__all__ = [
    "ArchivoAlmacenamiento",
    "CatalogoDanio",
    "Cliente",
    "ConfiguracionTaller",
    "ConfirmacionIngreso",
    "DiagnosticoFinal",
    "DiagnosticoIA",
    "DiagnosticoIAImagen",
    "Dispositivo",
    "FechaEstimada",
    "HistorialEstado",
    "ImagenTicket",
    "IntentoAcceso",
    "LineaOrdenTrabajo",
    "Marca",
    "NotificacionCliente",
    "NotificacionUsuario",
    "OrdenTrabajo",
    "ReferenciaDiagnostico",
    "TerminosCondiciones",
    "Ticket",
    "TipoDispositivo",
    "Usuario",
    "UsuarioEspecialidad",
]
