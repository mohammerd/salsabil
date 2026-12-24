from __future__ import annotations

from threading import RLock
from typing import Any, Protocol
from uuid import uuid4

import httpx


class ContextStore(Protocol):
    async def upsert_source(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]: ...
    async def upsert_entity(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]: ...
    async def upsert_fact(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]: ...
    async def upsert_relationship(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]: ...
    async def upsert_attention_item(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]: ...
    async def add_ingest_run(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]: ...
    async def search(self, user_id: str, query: str, limit: int) -> list[dict[str, Any]]: ...
    async def overview(self, user_id: str, limit: int) -> dict[str, Any]: ...
    async def review_fact(self, user_id: str, fact_id: str, review_status: str) -> dict[str, Any] | None: ...


class SupabaseContextStore:
    """PostgREST store that uses the user's JWT so Supabase RLS remains the owner boundary."""

    def __init__(self, base_url: str, anon_key: str, access_token: str) -> None:
        self.base_url = base_url.rstrip("/")
        self.anon_key = anon_key
        self.access_token = access_token

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict[str, str] | None = None,
        body: dict[str, Any] | None = None,
        prefer: str | None = None,
    ) -> Any:
        headers = {
            "apikey": self.anon_key,
            "Authorization": f"Bearer {self.access_token}",
            "Accept": "application/json",
        }
        if body is not None:
            headers["Content-Type"] = "application/json"
        if prefer:
            headers["Prefer"] = prefer
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.request(
                    method,
                    f"{self.base_url}/rest/v1/{path}",
                    params=params,
                    json=body,
                    headers=headers,
                )
        except httpx.HTTPError as exc:
            raise RuntimeError("Supabase data service is temporarily unavailable.") from exc

        if response.status_code >= 400:
            # Do not forward the provider body; it may contain implementation details.
            raise RuntimeError(f"Supabase data request failed ({response.status_code}).")
        if not response.content:
            return None
        try:
            return response.json()
        except ValueError:
            return None

    async def _upsert(
        self,
        table: str,
        conflict: str,
        payload: dict[str, Any],
    ) -> dict[str, Any]:
        result = await self._request(
            "POST",
            table,
            params={"on_conflict": conflict},
            body=payload,
            prefer="resolution=merge-duplicates,return=representation",
        )
        if not isinstance(result, list) or not result:
            raise RuntimeError(f"Supabase did not return the saved {table} record.")
        return result[0]

    async def upsert_source(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._upsert(
            "context_sources",
            "user_id,provider,external_id,content_hash",
            {"user_id": user_id, **payload},
        )

    async def upsert_entity(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._upsert(
            "context_entities",
            "user_id,entity_type,normalized_name",
            {"user_id": user_id, **payload},
        )

    async def upsert_fact(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        existing = await self._request(
            "GET",
            "context_facts",
            params={
                "select": "review_status,reviewed_by_user,entity_id",
                "user_id": f"eq.{user_id}",
                "source_id": f"eq.{payload['source_id']}",
                "fingerprint": f"eq.{payload['fingerprint']}",
                "limit": "1",
            },
        )
        if (
            isinstance(existing, list)
            and existing
            and existing[0].get("reviewed_by_user") is True
        ):
            payload = {
                **payload,
                "review_status": existing[0]["review_status"],
                "reviewed_by_user": True,
            }
        if (
            isinstance(existing, list)
            and existing
            and payload.get("entity_id") is None
            and existing[0].get("entity_id") is not None
        ):
            payload = {**payload, "entity_id": existing[0]["entity_id"]}
        return await self._upsert(
            "context_facts",
            "user_id,source_id,fingerprint",
            {"user_id": user_id, **payload},
        )

    async def upsert_relationship(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._upsert(
            "context_relationships",
            "user_id,source_id,from_entity_id,to_entity_id,relationship_type",
            {"user_id": user_id, **payload},
        )

    async def upsert_attention_item(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        existing = await self._request(
            "GET",
            "attention_items",
            params={
                "select": "status",
                "user_id": f"eq.{user_id}",
                "fact_id": f"eq.{payload['fact_id']}",
                "limit": "1",
            },
        )
        if isinstance(existing, list) and existing and existing[0].get("status") != "open":
            payload = {**payload, "status": existing[0]["status"]}
        return await self._upsert(
            "attention_items",
            "user_id,fact_id",
            {"user_id": user_id, **payload},
        )

    async def add_ingest_run(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        result = await self._request(
            "POST",
            "context_ingest_runs",
            body={"user_id": user_id, **payload},
            prefer="return=representation",
        )
        if not isinstance(result, list) or not result:
            raise RuntimeError("Supabase did not return the ingestion record.")
        return result[0]

    async def search(self, user_id: str, query: str, limit: int) -> list[dict[str, Any]]:
        result = await self._request(
            "POST",
            "rpc/search_context",
            body={"query_text": query, "result_limit": limit},
        )
        return result if isinstance(result, list) else []

    async def overview(self, user_id: str, limit: int) -> dict[str, Any]:
        async def count(table: str, filter_query: dict[str, str] | None = None) -> int:
            params = {"select": "id", **(filter_query or {})}
            headers_result = await self._request_with_headers(
                "GET", table, params=params, range_header="0-0"
            )
            return headers_result

        async def count_open_attention() -> list[dict[str, Any]]:
            rows = await self._request(
                "GET",
                "attention_items",
                params={
                    "select": "id,title,due_at,impact,confidence,priority_score,priority_reasons,status",
                    "status": "in.(open,acknowledged)",
                    "order": "priority_score.desc,due_at.asc",
                    "limit": str(limit),
                },
            )
            return rows if isinstance(rows, list) else []

        sources, entities, facts, attention, open_items = await asyncio.gather(
            count("context_sources"),
            count("context_entities"),
            count("context_facts"),
            count("attention_items"),
            count_open_attention(),
        )
        return {
            "sources": sources,
            "entities": entities,
            "facts": facts,
            "attention_items": attention,
            "open_attention_items": open_items,
        }

    async def _request_with_headers(
        self, method: str, path: str, *, params: dict[str, str], range_header: str
    ) -> int:
        headers = {
            "apikey": self.anon_key,
            "Authorization": f"Bearer {self.access_token}",
            "Accept": "application/json",
            "Prefer": "count=exact",
            "Range": range_header,
        }
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                response = await client.request(
                    method,
                    f"{self.base_url}/rest/v1/{path}",
                    params=params,
                    headers=headers,
                )
        except httpx.HTTPError as exc:
            raise RuntimeError("Supabase data service is temporarily unavailable.") from exc
        if response.status_code >= 400:
            raise RuntimeError(f"Supabase data request failed ({response.status_code}).")
        content_range = response.headers.get("content-range", "*/0")
        try:
            return int(content_range.rsplit("/", 1)[1])
        except (IndexError, ValueError):
            return 0

    async def review_fact(
        self, user_id: str, fact_id: str, review_status: str
    ) -> dict[str, Any] | None:
        result = await self._request(
            "PATCH",
            "context_facts",
            params={"id": f"eq.{fact_id}", "user_id": f"eq.{user_id}", "select": "*"},
            body={"review_status": review_status, "reviewed_by_user": True},
            prefer="return=representation",
        )
        return result[0] if isinstance(result, list) and result else None


class InMemoryContextStore:
    """Deterministic per-user store for unit tests and local API development only."""

    def __init__(self) -> None:
        self.sources: dict[tuple[str, str, str, str], dict[str, Any]] = {}
        self.entities: dict[tuple[str, str, str], dict[str, Any]] = {}
        self.facts: dict[tuple[str, str, str], dict[str, Any]] = {}
        self.relationships: dict[tuple[str, str, str, str, str], dict[str, Any]] = {}
        self.attention: dict[tuple[str, str], dict[str, Any]] = {}
        self.ingest_runs: list[dict[str, Any]] = []
        self._lock = RLock()

    async def _upsert(self, target: dict[Any, dict[str, Any]], key: Any, payload: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            current = target.get(key)
            saved = {**(current or {}), **payload, "id": (current or {}).get("id", str(uuid4()))}
            target[key] = saved
            return saved.copy()

    async def upsert_source(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._upsert(
            self.sources,
            (
                user_id,
                payload["provider"],
                payload["external_id"],
                payload["content_hash"],
            ),
            {"user_id": user_id, **payload},
        )

    async def upsert_entity(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._upsert(
            self.entities, (user_id, payload["entity_type"], payload["normalized_name"]),
            {"user_id": user_id, **payload},
        )

    async def upsert_fact(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        key = (user_id, payload["source_id"], payload["fingerprint"])
        with self._lock:
            existing = self.facts.get(key)
            if existing and existing.get("reviewed_by_user") is True:
                payload = {
                    **payload,
                    "review_status": existing["review_status"],
                    "reviewed_by_user": True,
                }
            return await self._upsert(
                self.facts, key, {"user_id": user_id, **payload}
            )

    async def upsert_relationship(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._upsert(
            self.relationships,
            (
                user_id, payload["source_id"], payload["from_entity_id"],
                payload["to_entity_id"], payload["relationship_type"],
            ),
            {"user_id": user_id, **payload},
        )

    async def upsert_attention_item(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        key = (user_id, payload["fact_id"])
        with self._lock:
            existing = self.attention.get(key)
            if existing and existing.get("status") != "open":
                payload = {**payload, "status": existing["status"]}
            return await self._upsert(
                self.attention, key, {"user_id": user_id, **payload}
            )

    async def add_ingest_run(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        saved = {"id": str(uuid4()), "user_id": user_id, **payload}
        with self._lock:
            self.ingest_runs.append(saved)
        return saved

    async def search(self, user_id: str, query: str, limit: int) -> list[dict[str, Any]]:
        terms = [term.casefold() for term in query.split() if term.strip()]
        results: list[dict[str, Any]] = []
        for (owner, _, _, _), source in self.sources.items():
            if owner != user_id:
                continue
            haystack = f'{source.get("title", "")} {source.get("content_excerpt", "")}'.casefold()
            if all(term in haystack for term in terms):
                results.append({
                    "record_type": "source", "record_id": source["id"],
                    "title": source["title"], "snippet": source["content_excerpt"][:800],
                    "source_id": source["id"], "occurred_at": source.get("occurred_at"),
                    "confidence": 1.0, "relevance": float(len(terms)),
                })
        for (owner, _, _), fact in self.facts.items():
            if owner != user_id:
                continue
            haystack = " ".join(str(fact.get(k) or "") for k in (
                "subject", "predicate", "object_text", "evidence_excerpt"
            )).casefold()
            if all(term in haystack for term in terms) and fact.get("review_status") != "rejected":
                source = next(
                    (s for (source_owner, _, _, _), s in self.sources.items()
                     if source_owner == user_id and s["id"] == fact["source_id"]),
                    {},
                )
                results.append({
                    "record_type": "fact", "record_id": fact["id"],
                    "title": fact["subject"], "snippet": fact["evidence_excerpt"][:800],
                    "source_id": fact["source_id"], "occurred_at": source.get("occurred_at"),
                    "confidence": fact["confidence"], "relevance": 1.0 + fact["confidence"],
                })
        return sorted(
            results, key=lambda row: (row["relevance"], row.get("occurred_at") or ""), reverse=True
        )[:limit]

    async def overview(self, user_id: str, limit: int) -> dict[str, Any]:
        sources = [row for (owner, _, _, _), row in self.sources.items() if owner == user_id]
        entities = [row for (owner, _, _), row in self.entities.items() if owner == user_id]
        facts = [row for (owner, _, _), row in self.facts.items() if owner == user_id]
        attention = [row for (owner, _), row in self.attention.items() if owner == user_id]
        open_items = [
            row for row in attention if row.get("status") in {"open", "acknowledged"}
        ]
        open_items.sort(key=lambda row: row.get("priority_score", 0), reverse=True)
        return {
            "sources": len(sources),
            "entities": len(entities),
            "facts": len(facts),
            "attention_items": len(attention),
            "open_attention_items": open_items[:limit],
        }

    async def review_fact(
        self, user_id: str, fact_id: str, review_status: str
    ) -> dict[str, Any] | None:
        with self._lock:
            for key, fact in list(self.facts.items()):
                if key[0] == user_id and fact["id"] == fact_id:
                    updated = {
                        **fact,
                        "review_status": review_status,
                        "reviewed_by_user": True,
                    }
                    self.facts[key] = updated
                    return updated.copy()
        return None
