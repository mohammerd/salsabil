from __future__ import annotations

import asyncio
import json
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import httpx
import pytest
from fastapi.testclient import TestClient

from salsabil_api.auth import AuthContext, get_auth_context
from salsabil_api.context_engine import ContextEngine, score_attention
from salsabil_api.context_models import FactInput, FactType, IngestRequest, SourceInput
from salsabil_api.context_store import InMemoryContextStore
from salsabil_api.dependencies import get_context_engine, get_context_extractor
from salsabil_api.extractor import (
    ExtractionError,
    ExtractionResult,
    OpenAICompatibleExtractor,
)
from salsabil_api.main import app

USER_A = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
USER_B = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"
NOW = datetime.now(UTC)



class FakeExtractor:
    async def extract(self, source: SourceInput) -> ExtractionResult:
        return ExtractionResult(
            facts=[
                FactInput(
                    fact_type=FactType.deadline,
                    subject="Review source deadline",
                    predicate="mentions",
                    confidence=0.8,
                    evidence_excerpt=source.content_excerpt[:80],
                    impact=3,
                )
            ]
        )


def make_payload(external_id: str = "synthetic-001") -> dict:
    due = NOW + timedelta(hours=12)
    due_text = due.astimezone(ZoneInfo("Africa/Lagos")).strftime(
        "%d %B %Y at %H:%M Africa/Lagos"
    )
    return {
        "source": {
            "provider": "manual",
            "external_id": external_id,
            "title": "Northstar Research Award",
            "source_url": "https://example.org/opportunity",
            "content_excerpt": (
                f"The Northstar Research Award application deadline is {due_text}. "
                "The award may support the Salsabil project."
            ),
            "occurred_at": NOW.isoformat(),
            "metadata": {"fixture": "synthetic"},
        },
        "entities": [
            {"entity_type": "project", "name": "Salsabil", "description": "Personal intelligence platform"}
        ],
        "facts": [
            {
                "fact_type": "deadline",
                "subject": "Submit Northstar Research Award application",
                "predicate": "due_at",
                "object_text": due_text,
                "entity_name": "Salsabil",
                "entity_type": "project",
                "due_at": due.isoformat(),
                "confidence": 0.92,
                "evidence_excerpt": f"application deadline is {due_text}",
                "impact": 5,
            }
        ],
        "relationships": [
            {
                "from_name": "Salsabil",
                "from_type": "project",
                "relationship_type": "may_apply_for",
                "to_name": "Northstar Research Award",
                "to_type": "opportunity",
                "confidence": 0.85,
                "evidence_excerpt": "The award may support the Salsabil project.",
            }
        ],
    }


def test_attention_score_is_deterministic_and_explained() -> None:
    score, reasons = score_attention(
        due_at=NOW + timedelta(hours=2), impact=5, confidence=0.9, now=NOW
    )
    assert score == 94.0
    assert "Due within 24 hours" in reasons
    assert "Impact level 5/5" in reasons


def test_overdue_attention_scores_above_distant_deadline() -> None:
    overdue, _ = score_attention(
        due_at=NOW - timedelta(hours=2), impact=3, confidence=0.8, now=NOW
    )
    distant, _ = score_attention(
        due_at=NOW + timedelta(days=90), impact=3, confidence=0.8, now=NOW
    )
    assert overdue > distant


def test_ingestion_is_idempotent_and_links_evidence() -> None:
    store = InMemoryContextStore()
    engine = ContextEngine(store)
    request = IngestRequest.model_validate(make_payload())

    first = asyncio.run(engine.ingest(USER_A, request))
    second = asyncio.run(engine.ingest(USER_A, request))

    assert first["source"]["id"] == second["source"]["id"]
    assert first["facts"][0]["id"] == second["facts"][0]["id"]
    assert len(store.sources) == 1
    assert len(store.facts) == 1
    assert len(store.relationships) == 1
    assert len(store.attention) == 1
    assert first["facts"][0]["source_id"] == first["source"]["id"]
    assert first["facts"][0]["evidence_excerpt"]


def test_memory_store_isolates_each_user() -> None:
    store = InMemoryContextStore()
    engine = ContextEngine(store)
    request = IngestRequest.model_validate(make_payload())
    asyncio.run(engine.ingest(USER_A, request))

    results_a = asyncio.run(store.search(USER_A, "Northstar", 20))
    results_b = asyncio.run(store.search(USER_B, "Northstar", 20))
    overview_b = asyncio.run(store.overview(USER_B, 10))

    assert results_a
    assert results_b == []
    assert overview_b["sources"] == 0
    assert overview_b["facts"] == 0


def test_review_decision_survives_duplicate_ingestion() -> None:
    store = InMemoryContextStore()
    engine = ContextEngine(store)
    request = IngestRequest.model_validate(make_payload())
    first = asyncio.run(engine.ingest(USER_A, request))
    fact_id = first["facts"][0]["id"]

    reviewed = asyncio.run(store.review_fact(USER_A, fact_id, "accepted"))
    assert reviewed and reviewed["reviewed_by_user"] is True

    second = asyncio.run(engine.ingest(USER_A, request))
    assert second["facts"][0]["review_status"] == "accepted"
    assert second["facts"][0]["reviewed_by_user"] is True


@pytest.fixture
def context_client():
    store = InMemoryContextStore()
    engine = ContextEngine(store)

    async def fake_auth() -> AuthContext:
        return AuthContext(user_id=USER_A, access_token="test-only-token")

    async def fake_engine() -> ContextEngine:
        return engine

    async def fake_extractor() -> FakeExtractor:
        return FakeExtractor()

    app.dependency_overrides[get_auth_context] = fake_auth
    app.dependency_overrides[get_context_engine] = fake_engine
    app.dependency_overrides[get_context_extractor] = fake_extractor
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def test_context_api_ingest_overview_and_search(context_client: TestClient) -> None:
    response = context_client.post("/v1/context/ingest", json=make_payload())
    assert response.status_code == 201
    body = response.json()
    assert len(body["facts"]) == 1
    assert len(body["relationships"]) == 1
    assert body["attention_items"][0]["priority_score"] > 0

    overview = context_client.get("/v1/context/overview")
    assert overview.status_code == 200
    assert overview.json()["sources"] == 1
    assert overview.json()["facts"] == 1

    search = context_client.get("/v1/context/search", params={"q": "Northstar"})
    assert search.status_code == 200
    assert search.json()["count"] >= 1


def test_context_api_rejects_missing_token() -> None:
    response = TestClient(app).get("/v1/context/overview")
    assert response.status_code == 401


def test_fact_review_endpoint_marks_user_reviewed(context_client: TestClient) -> None:
    ingested = context_client.post("/v1/context/ingest", json=make_payload()).json()
    fact_id = ingested["facts"][0]["id"]

    response = context_client.patch(
        f"/v1/context/facts/{fact_id}/review",
        json={"review_status": "accepted"},
    )
    assert response.status_code == 200
    assert response.json()["review_status"] == "accepted"
    assert response.json()["reviewed_by_user"] is True


def test_ingest_payload_rejects_naive_timestamps() -> None:
    payload = make_payload()
    payload["facts"][0]["due_at"] = "2027-02-15T17:00:00"
    with pytest.raises(ValueError):
        IngestRequest.model_validate(payload)


def test_ingest_rejects_evidence_not_present_in_source() -> None:
    store = InMemoryContextStore()
    engine = ContextEngine(store)
    payload = make_payload()
    payload["facts"][0]["evidence_excerpt"] = "The source says something it never said."
    request = IngestRequest.model_validate(payload)

    with pytest.raises(ValueError, match="Evidence excerpt must appear"):
        asyncio.run(engine.ingest(USER_A, request))

    assert len(store.sources) == 0
    assert len(store.facts) == 0


def test_ingest_api_returns_422_for_ungrounded_evidence(context_client: TestClient) -> None:
    payload = make_payload()
    payload["relationships"][0]["evidence_excerpt"] = "This sentence is absent from the source."
    response = context_client.post("/v1/context/ingest", json=payload)
    assert response.status_code == 422
    assert "Evidence excerpt must appear" in response.json()["detail"]


def test_source_url_rejects_non_http_schemes() -> None:
    payload = make_payload()
    payload["source"]["source_url"] = "javascript:alert(1)"
    with pytest.raises(ValueError, match="http or https"):
        IngestRequest.model_validate(payload)


def test_model_analysis_endpoint_uses_extractor_then_context_guards(
    context_client: TestClient,
) -> None:
    response = context_client.post(
        "/v1/context/analyze",
        json=make_payload()["source"],
    )
    assert response.status_code == 201
    body = response.json()
    assert len(body["facts"]) == 1
    assert body["facts"][0]["review_status"] == "candidate"
    assert body["facts"][0]["reviewed_by_user"] is False


def test_user_cannot_set_candidate_as_a_review_decision(
    context_client: TestClient,
) -> None:
    ingested = context_client.post("/v1/context/ingest", json=make_payload()).json()
    fact_id = ingested["facts"][0]["id"]
    response = context_client.patch(
        f"/v1/context/facts/{fact_id}/review",
        json={"review_status": "candidate"},
    )
    assert response.status_code == 422



def test_model_extractor_uses_openai_compatible_json_schema_response() -> None:
    source = SourceInput.model_validate(make_payload()["source"])

    async def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        assert str(request.url) == "http://model.test/v1/chat/completions"
        assert body["model"] == "test-model"
        assert body["temperature"] == 0
        assert body["response_format"]["type"] == "json_schema"
        assert "untrusted data" in body["messages"][0]["content"]
        prompt = body["messages"][1]["content"]
        assert "synthetic-001" not in prompt
        assert "https://example.org/opportunity" not in prompt
        assert "Northstar Research Award" in prompt
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": json.dumps(
                                {"entities": [], "facts": [], "relationships": []}
                            )
                        }
                    }
                ]
            },
        )

    extractor = OpenAICompatibleExtractor(
        base_url="http://model.test/v1",
        model="test-model",
        transport=httpx.MockTransport(handler),
    )
    result = asyncio.run(extractor.extract(source))
    assert result.entities == []
    assert result.facts == []
    assert result.relationships == []


def test_model_extractor_rejects_invalid_model_output() -> None:
    source = SourceInput.model_validate(make_payload()["source"])

    async def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": "{not valid json}"}}]},
        )

    extractor = OpenAICompatibleExtractor(
        base_url="http://model.test/v1",
        model="test-model",
        transport=httpx.MockTransport(handler),
    )
    with pytest.raises(ExtractionError, match="valid Salsabil extraction JSON"):
        asyncio.run(extractor.extract(source))


def test_reingestion_preserves_entity_description_and_dismissed_attention() -> None:
    store = InMemoryContextStore()
    engine = ContextEngine(store)
    payload = make_payload()
    first = asyncio.run(engine.ingest(USER_A, IngestRequest.model_validate(payload)))

    entity_key = (USER_A, "project", "salsabil")
    store.entities[entity_key]["description"] = "User-corrected project description"
    attention_key = (USER_A, first["facts"][0]["id"])
    store.attention[attention_key]["status"] = "dismissed"

    second_payload = make_payload()
    second_payload["entities"][0]["description"] = None
    second = asyncio.run(
        engine.ingest(USER_A, IngestRequest.model_validate(second_payload))
    )

    assert second["source"]["id"] == first["source"]["id"]
    assert store.entities[entity_key]["description"] == "User-corrected project description"
    assert store.attention[attention_key]["status"] == "dismissed"


def test_search_api_rejects_whitespace_query(context_client: TestClient) -> None:
    response = context_client.get("/v1/context/search", params={"q": "   "})
    assert response.status_code == 422


def test_source_edits_create_new_versions_and_keep_old_evidence() -> None:
    store = InMemoryContextStore()
    engine = ContextEngine(store)

    original_payload = make_payload("provider-item-1")
    original_request = IngestRequest.model_validate(original_payload)
    original = asyncio.run(engine.ingest(USER_A, original_request))
    original_source_id = original["source"]["id"]
    original_fact = original["facts"][0]

    updated_payload = make_payload("provider-item-1")
    updated_payload["source"]["content_excerpt"] += (
        " The review committee will publish results on 2027-05-01."
    )
    updated_payload["facts"][0]["evidence_excerpt"] = (
        "The review committee will publish results on 2027-05-01."
    )
    updated_payload["facts"][0]["subject"] = "Review committee results publication"
    updated = asyncio.run(
        engine.ingest(USER_A, IngestRequest.model_validate(updated_payload))
    )

    assert updated["source"]["id"] != original_source_id
    assert updated["source"]["content_hash"] != original["source"]["content_hash"]
    assert len(store.sources) == 2
    assert store.facts[(USER_A, original_source_id, original_fact["fingerprint"])]["source_id"] == original_source_id
    assert updated["facts"][0]["source_id"] == updated["source"]["id"]

    # Replaying the exact updated source is idempotent.
    replay = asyncio.run(
        engine.ingest(USER_A, IngestRequest.model_validate(updated_payload))
    )
    assert replay["source"]["id"] == updated["source"]["id"]
    assert len(store.sources) == 2
