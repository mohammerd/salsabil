from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from salsabil_api.config import get_settings
from salsabil_api.context_routes import router as context_router
from salsabil_api.project_routes import router as project_router

settings = get_settings()

app = FastAPI(
    title="Salsabil API",
    description=(
        "Salsabil Context Engine API. External source integrations and actions "
        "remain disabled until separately configured."
    ),
    version="0.3.0",
    docs_url="/docs" if settings.salsabil_env != "production" else None,
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["Content-Type", "Authorization"],
)

app.include_router(context_router)
app.include_router(project_router)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    """Return process health only; this endpoint exposes no account data."""
    return {"status": "ok", "service": "salsabil-api", "version": app.version}


@app.get("/v1/status", tags=["system"])
def status() -> dict[str, object]:
    """Report implemented capabilities without implying providers are connected."""
    return {
        "stage": "project_execution_engine_v1",
        "integrations": {
            "gmail": "disconnected",
            "google_calendar": "disconnected",
            "github": "disconnected",
            "phone": "disabled",
        },
        "capabilities": {
            "context_ingestion_api": True,
            "model_extraction": (
                "configured"
                if settings.extraction_enabled and settings.extractor_model
                else "disabled"
            ),
            "evidence_linked_facts": True,
            "temporal_relationships": True,
            "context_search": True,
            "deterministic_prioritisation": True,
            "project_workspaces": True,
            "dependency_aware_work_items": True,
            "immutable_action_proposals": True,
            "project_planning": (
                "configured"
                if settings.tinker_planning_enabled and settings.tinker_api_key
                else "disabled"
            ),
            "external_action_execution": False,
            "read_only_provider_connections": False,
            "briefings": False,
            "outbound_calls": False,
            "external_actions": False,
        },
        "approval_required_for_external_actions": True,
    }
