from app.adapters.ai.falso import FalsoDiagnostico
from app.adapters.ai.openai_diagnostico import OpenAIDiagnostico
from app.adapters.ai.puerto import DiagnosticoIAPuerto
from app.core.config import obtener_configuracion


def crear_diagnostico_ia() -> DiagnosticoIAPuerto:
    cfg = obtener_configuracion()
    if cfg.ia_proveedor == "falso":
        return FalsoDiagnostico()
    return OpenAIDiagnostico(
        cfg.openai_api_key, cfg.openai_model, cfg.openai_timeout_s, cfg.openai_razonamiento
    )
