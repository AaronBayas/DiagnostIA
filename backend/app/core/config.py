"""Configuracion de la aplicacion (variables de entorno) y constantes de negocio."""

from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

SECRETO_DESARROLLO = "desarrollo-no-usar-en-produccion-" + "x" * 32
LONGITUD_MINIMA_SECRETO = 32


class Configuracion(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    app_env: Literal["development", "test", "production"] = "development"
    app_url_publica: str = "http://localhost:5173"
    tz: str = "America/Guayaquil"

    database_url: str = "postgresql+psycopg://diagnostia:cambia_esta_clave@localhost:5432/diagnostia"

    jwt_secreto: str = SECRETO_DESARROLLO
    jwt_min_acceso: int = 30
    jwt_horas_renovacion: int = 8

    openai_api_key: str = ""
    openai_model: str = "gpt-6.1-terra"
    openai_timeout_s: int = 30
    openai_razonamiento: Literal["none", "low", "medium", "high"] = "low"

    smtp_host: str = "localhost"
    smtp_port: int = 1025
    smtp_usuario: str = ""
    smtp_clave: str = ""
    smtp_remitente: str = "DiagnostIA <no-responder@diagnostia.ec>"

    whatsapp_proveedor: Literal["consola", "meta"] = "consola"
    whatsapp_token: str = ""
    whatsapp_phone_number_id: str = ""

    almacenamiento_ruta: str = "./storage"
    almacenamiento_proveedor: Literal["bd", "disco"] = "bd"

    ia_proveedor: Literal["openai", "falso"] = "openai"

    # Carpeta de los respaldos automaticos; vacia = desactivados
    respaldo_ruta: str = ""

    @property
    def es_produccion(self) -> bool:
        return self.app_env == "production"

    @model_validator(mode="after")
    def _segura_en_produccion(self) -> "Configuracion":
        """En produccion no arranca con la clave de ejemplo ni sin HTTPS (las cookies son Secure)."""
        if not self.es_produccion:
            return self
        if self.jwt_secreto == SECRETO_DESARROLLO or len(self.jwt_secreto) < LONGITUD_MINIMA_SECRETO:
            raise ValueError(
                f"JWT_SECRETO debe ser propio y tener al menos {LONGITUD_MINIMA_SECRETO} caracteres en producción"
            )
        if not self.app_url_publica.startswith("https://"):
            raise ValueError("APP_URL_PUBLICA debe empezar con https:// en producción")
        return self


@lru_cache
def obtener_configuracion() -> Configuracion:
    return Configuracion()


# Acceso del personal (RN-03, RNF-01)
MAX_INTENTOS_LOGIN = 5
MINUTOS_BLOQUEO_LOGIN = 15
LONGITUD_MINIMA_CONTRASENA = 8
LONGITUD_CONTRASENA_PROVISIONAL = 12
ALFABETO_CONTRASENA_PROVISIONAL = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKMNPQRSTUVWXYZ23456789"

# Recuperacion de contrasena por correo
MINUTOS_ENLACE_RECUPERACION = 30
MINUTOS_ENTRE_RECUPERACIONES = 2

# Portal publico (RN-23)
MAX_INTENTOS_PORTAL = 5
MINUTOS_VENTANA_PORTAL = 15
MINUTOS_BLOQUEO_PORTAL = 15
MINUTOS_SESION_PUBLICA = 30

# Codigo de seguimiento (RN-07)
ALFABETO_CODIGO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
LONGITUD_CODIGO = 6
REINTENTOS_CODIGO = 10

# Confirmacion de ingreso (RNF-05)
BYTES_TOKEN_CONFIRMACION = 32

# Fotos (RN-11): las tres zonas son obligatorias, cada una desde un angulo distinto
MAX_FOTOS = 3
MAX_BYTES_FOTO = 8 * 1024 * 1024
LADO_MAXIMO_FOTO = 1920
LADO_MAXIMO_FOTO_IA = 1024
ZONAS_FOTO = {1: "Vista general", 2: "Zona afectada", 3: "Otra zona afectada"}
HORAS_VIDA_FOTO_TEMPORAL = 48

# Fechas estimadas en dias habiles desde la recepcion (RN-22)
DIAS_HABILES_ESTIMADOS = {"DIAGNOSTICO": 1, "EN_REPARACION": 2, "PRUEBAS": 3, "LISTO": 4}
HORA_ESTIMADA = 17

# Avisos (RNF-10, RN-24)
MINUTOS_REINTENTO_AVISOS = (1, 5, 15)
SEGUNDOS_CICLO_TRABAJADOR = 15
SEGUNDOS_CICLO_VENCIMIENTOS = 300

# Respaldo automatico de la base (RNF-24)
HORA_RESPALDO = 22
RESPALDOS_CONSERVADOS = 7
MINUTOS_REINTENTO_RESPALDO = 60
MINUTOS_MAXIMOS_RESPALDO = 30
SEGUNDOS_CICLO_RESPALDOS = 60

# Paginacion
TAMANO_PAGINA = 20

# Taller (texto del aviso de finalizacion)
HORARIO_ATENCION = "de lunes a viernes de 08:30 a 18:00"
