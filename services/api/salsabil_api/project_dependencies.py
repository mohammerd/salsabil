from __future__ import annotations

from functools import lru_cache

from fastapi import Depends, HTTPException

from salsabil_api.auth import AuthContext, get_auth_context
from salsabil_api.config import get_settings
from salsabil_api.project_engine import ProjectEngine
from salsabil_api.project_planner import PlannerUnavailable, ProjectPlanner, TinkerProjectPlanner
from salsabil_api.project_store import InMemoryProjectStore, SupabaseProjectStore


@lru_cache
def get_development_project_store() -> InMemoryProjectStore:
    return InMemoryProjectStore()


async def get_project_engine(
    auth: AuthContext = Depends(get_auth_context),
) -> ProjectEngine:
    settings = get_settings()
    if settings.context_store_backend == "memory":
        if settings.salsabil_env == "production":
            raise HTTPException(
                status_code=503,
                detail="In-memory project storage is disabled in production.",
            )
        store = get_development_project_store()
    elif settings.context_store_backend == "supabase":
        anon_key = (
            settings.supabase_anon_key.get_secret_value().strip()
            if settings.supabase_anon_key
            else ""
        )
        if not settings.supabase_url or not anon_key:
            raise HTTPException(
                status_code=503,
                detail="Supabase project storage is not configured.",
            )
        store = SupabaseProjectStore(settings.supabase_url, anon_key, auth.access_token)
    else:
        raise HTTPException(
            status_code=503,
            detail="Project storage backend is not configured.",
        )
    return ProjectEngine(store)


async def get_project_planner() -> ProjectPlanner:
    settings = get_settings()
    api_key = settings.tinker_api_key.get_secret_value().strip() if settings.tinker_api_key else ""
    if not settings.tinker_planning_enabled:
        raise HTTPException(
            status_code=503,
            detail="Tinker project planning is disabled. Enable it explicitly after configuring Tinker.",
        )
    if not api_key:
        raise HTTPException(
            status_code=503,
            detail="TINKER_API_KEY is not configured for this service.",
        )
    try:
        return TinkerProjectPlanner(
            api_key=api_key,
            model_id=settings.tinker_model_id,
            checkpoint_path=settings.tinker_checkpoint_path,
            effort=settings.tinker_reasoning_effort,
            max_tokens=settings.tinker_plan_max_tokens,
        )
    except (ValueError, PlannerUnavailable) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
