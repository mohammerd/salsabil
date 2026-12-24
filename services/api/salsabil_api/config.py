from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Explicit configuration; the service-role key is intentionally not supported here."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    salsabil_env: str = "development"
    frontend_origin: str = "http://localhost:3000"
    context_store_backend: str = "memory"
    supabase_url: str | None = None
    supabase_anon_key: str | None = None


@lru_cache
def get_settings() -> Settings:
    return Settings()
