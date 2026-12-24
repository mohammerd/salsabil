from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from salsabil_api.auth import AuthContext, get_auth_context
from salsabil_api.context_engine import ContextEngine
from salsabil_api.context_models import (
    ContextOverview,
    FactReviewRequest,
    IngestRequest,
    SearchResponse,
    SourceInput,
)
from salsabil_api.dependencies import get_context_engine, get_context_extractor
from salsabil_api.extractor import ContextExtractor, ExtractionError

router = APIRouter(prefix="/v1/context", tags=["context-engine"])


@router.post("/ingest", status_code=status.HTTP_201_CREATED)
async def ingest_source(
    request: IngestRequest,
    auth: AuthContext = Depends(get_auth_context),
    engine: ContextEngine = Depends(get_context_engine),
):
    try:
        return await engine.ingest(auth.user_id, request)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/analyze", status_code=status.HTTP_201_CREATED)
async def analyze_source(
    source: SourceInput,
    auth: AuthContext = Depends(get_auth_context),
    engine: ContextEngine = Depends(get_context_engine),
    extractor: ContextExtractor = Depends(get_context_extractor),
):
    """Extract candidate context with the configured model, then validate and ingest it."""
    try:
        extraction = await extractor.extract(source)
        request = IngestRequest(
            source=source,
            entities=extraction.entities,
            facts=extraction.facts,
            relationships=extraction.relationships,
        )
        return await engine.ingest(auth.user_id, request)
    except ExtractionError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/search", response_model=SearchResponse)
async def search_context(
    q: str = Query(min_length=2, max_length=200),
    limit: int = Query(default=20, ge=1, le=100),
    auth: AuthContext = Depends(get_auth_context),
    engine: ContextEngine = Depends(get_context_engine),
):
    query_text = q.strip()
    if len(query_text) < 2:
        raise HTTPException(status_code=422, detail="Search query must contain at least two non-space characters.")
    try:
        results = await engine.store.search(auth.user_id, query_text, limit)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return SearchResponse(query=query_text, results=results, count=len(results))


@router.get("/overview", response_model=ContextOverview)
async def context_overview(
    limit: int = Query(default=10, ge=1, le=50),
    auth: AuthContext = Depends(get_auth_context),
    engine: ContextEngine = Depends(get_context_engine),
):
    try:
        return await engine.store.overview(auth.user_id, limit)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.patch("/facts/{fact_id}/review")
async def review_fact(
    fact_id: str,
    request: FactReviewRequest,
    auth: AuthContext = Depends(get_auth_context),
    engine: ContextEngine = Depends(get_context_engine),
):
    saved = await engine.store.review_fact(
        auth.user_id, fact_id, request.review_status.value
    )
    if saved is None:
        raise HTTPException(status_code=404, detail="Fact not found.")
    return saved
