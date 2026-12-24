from __future__ import annotations

from functools import lru_cache

from fastapi import Depends, HTTPException

from salsabil_api.auth import AuthContext, get_auth_context
from salsabil_api.config import get_settings
from salsabil_api.context_engine import ContextEngine
from salsabil_api.context_store import InMemoryContextStore, SupabaseContextStore
from salsabil_api.extractor import ContextExtractor, OpenAICompatibleExtractor


@lru_cache
def get_development_store() -> InMemoryContextStore:
    return InMemoryContextStore()


async def get_context_engine(
    auth: AuthContext = Depends(get_auth_context),
) -> ContextEngine:
    settings = get_settings()
    if settings.context_store_backend == "memory":
        if settings.salsabil_env == "production":
            raise HTTPException(
                status_code=503,
                detail="In-memory context storage is disabled in production.",
            )
        store = get_development_store()
    elif settings.context_store_backend == "supabase":
        anon_key = (
            settings.supabase_anon_key.get_secret_value().strip()
            if settings.supabase_anon_key
            else ""
        )
        if not settings.supabase_url or not anon_key:
            raise HTTPException(
                status_code=503,
                detail="Supabase context storage is not configured.",
            )
        store = SupabaseContextStore(
            settings.supabase_url,
            anon_key,
            auth.access_token,
        )
    else:
        raise HTTPException(
            status_code=503,
            detail="Context storage backend is not configured.",
        )
    return ContextEngine(store)


async def get_context_extractor() -> ContextExtractor:
    settings = get_settings()
    if not settings.extraction_enabled:
        raise HTTPException(
            status_code=503,
            detail="Model extraction is disabled. Configure it explicitly before use.",
        )
    if not settings.extractor_model:
        raise HTTPException(
            status_code=503,
            detail="No extraction model is configured.",
        )
    api_key = (
        settings.extractor_api_key.get_secret_value().strip()
        if settings.extractor_api_key
        else ""
    )
    return OpenAICompatibleExtractor(
        base_url=settings.extractor_base_url,
        model=settings.extractor_model,
        api_key=api_key or None,
        timeout_seconds=settings.extractor_timeout_seconds,
    )
