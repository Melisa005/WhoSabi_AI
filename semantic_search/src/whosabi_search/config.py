import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()

def _float_env(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError as exc:
        raise RuntimeError(f"{name} must be a number") from exc

@dataclass(frozen=True)
class Settings:
    api_key: str = os.getenv("API_KEY", "")
    model_name: str = os.getenv("MODEL_NAME", "sentence-transformers/all-MiniLM-L6-v2")
    semantic_weight: float = _float_env("SEMANTIC_WEIGHT", 0.70)
    lexical_weight: float = _float_env("LEXICAL_WEIGHT", 0.30)
    cors_origins: list[str] = tuple(
        origin.strip() for origin in os.getenv("CORS_ORIGINS", "").split(",") if origin.strip()
    )
    log_level: str = os.getenv("LOG_LEVEL", "INFO")

settings = Settings()
if settings.semantic_weight < 0 or settings.lexical_weight < 0:
    raise RuntimeError("Search weights cannot be negative")
if settings.semantic_weight + settings.lexical_weight == 0:
    raise RuntimeError("At least one search weight must be greater than zero")
