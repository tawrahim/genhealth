from functools import lru_cache
from typing import Optional
import os
from dotenv import load_dotenv


# Load .env if present (no-op if absent)
load_dotenv()


def _get_bool(name: str, default: bool) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return str(val).strip().lower() in {"1", "true", "yes", "on"}


def _get_int(name: str, default: int) -> int:
    val = os.getenv(name)
    if val is None:
        return default
    try:
        return int(val)
    except Exception:
        return default


class Settings:
    def __init__(self):
        # Core
        self.app_name: str = os.getenv("APP_NAME", "GenHealth API")
        self.environment: str = os.getenv("ENVIRONMENT", "local")
        self.data_backend: str = os.getenv("DATA_BACKEND", "memory")

        # Google / Firestore
        self.google_project_id: Optional[str] = os.getenv("GOOGLE_PROJECT_ID")
        self.firestore_prefix: str = os.getenv("FIRESTORE_PREFIX", "")
        self.google_credentials_file: Optional[str] = os.getenv("GOOGLE_CREDENTIALS_FILE")

        # Extraction
        self.max_upload_mb: int = _get_int("MAX_UPLOAD_MB", 5)
        self.extract_save_text_snippet: bool = _get_bool("EXTRACT_SAVE_TEXT_SNIPPET", False)
        self.extract_snippet_chars: int = _get_int("EXTRACT_SNIPPET_CHARS", 300)

        # OpenAI
        self.openai_api_key: Optional[str] = os.getenv("OPENAI_API_KEY")
        self.openai_model: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.llm_rpm: int = _get_int("LLM_RPM", 10)

        # Caching
        self.cache_enabled: bool = _get_bool("CACHE_ENABLED", True)
        self.cache_ttl_seconds: int = _get_int("CACHE_TTL_SECONDS", 30)
        self.cache_maxsize: int = _get_int("CACHE_MAXSIZE", 1024)
        self.extract_cache_ttl_seconds: int = _get_int("EXTRACT_CACHE_TTL_SECONDS", 600)

        # Rate limiting
        self.rate_limit_enabled: bool = _get_bool("RATE_LIMIT_ENABLED", True)
        self.rate_limit_rpm: int = _get_int("RATE_LIMIT_RPM", 120)
        self.rate_limit_burst: int = _get_int("RATE_LIMIT_BURST", 60)
        self.rate_limit_extract_rpm: int = _get_int("RATE_LIMIT_EXTRACT_RPM", 10)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
