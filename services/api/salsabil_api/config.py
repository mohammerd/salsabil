from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Explicit configuration; no service-role key is accepted by this service."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    salsabil_env: str = "development"
    frontend_origin: str = "http://localhost:3000"
    context_store_backend: str = "memory"
    supabase_url: str | None = None
    supabase_anon_key: SecretStr | None = None

    extraction_enabled: bool = False
    extractor_base_url: str = "http://localhost:8001/v1"
    extractor_model: str | None = None
    extractor_api_key: SecretStr | None = None
    extractor_timeout_seconds: float = 45.0

    tinker_planning_enabled: bool = False
    tinker_api_key: SecretStr | None = None
    tinker_model_id: str = "thinkingmachines/Inkling-2-Small"
    tinker_checkpoint_path: str | None = None
    tinker_reasoning_effort: float = 0.9
    tinker_plan_max_tokens: int = 8192


@lru_cache
def get_settings() -> Settings:
    return Settings()
