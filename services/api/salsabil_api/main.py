from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from salsabil_api.config import get_settings

settings = get_settings()

app = FastAPI(
    title="Salsabil API",
    description="Private API foundation. Account integrations and external actions are disabled.",
    version="0.1.0",
    docs_url="/docs" if settings.salsabil_env != "production" else None,
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    """Return process health only; this endpoint exposes no account data."""
    return {"status": "ok", "service": "salsabil-api", "version": app.version}


@app.get("/v1/status", tags=["system"])
def status() -> dict[str, object]:
    """Report implemented capabilities without implying integrations are connected."""
    return {
        "stage": "foundation",
        "integrations": {
            "gmail": "disconnected",
            "google_calendar": "disconnected",
            "github": "disconnected",
            "phone": "disabled",
        },
        "capabilities": {
            "read_only_sources": False,
            "briefings": False,
            "outbound_calls": False,
            "external_actions": False,
        },
        "approval_required_for_external_actions": True,
    }
