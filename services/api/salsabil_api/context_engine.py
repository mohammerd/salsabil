from __future__ import annotations

import hashlib
import re
from datetime import UTC, datetime
from typing import Any

from salsabil_api.context_models import IngestRequest
from salsabil_api.context_store import ContextStore


def normalize_name(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip()).casefold()


def normalized_evidence_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip().casefold()


def ensure_evidence_is_grounded(
    source_title: str, source_excerpt: str, evidence: str
) -> None:
    source_text = normalized_evidence_text(f"{source_title} {source_excerpt}")
    evidence_text = normalized_evidence_text(evidence)
    if not evidence_text or evidence_text not in source_text:
        raise ValueError(
            "Evidence excerpt must appear in the supplied source title or content excerpt."
        )


def fingerprint_source(title: str, content_excerpt: str) -> str:
    canonical = "\\n".join(
        (
            normalized_evidence_text(title),
            normalized_evidence_text(content_excerpt),
        )
    )
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def fingerprint_fact(payload: dict[str, Any]) -> str:
    due_at = payload.get("due_at")
    if due_at:
        due_at = datetime.fromisoformat(str(due_at)).astimezone(UTC).isoformat()
    parts = [
        str(payload.get("fact_type", "")),
        normalize_name(str(payload.get("subject", ""))),
        normalize_name(str(payload.get("predicate", ""))),
        normalize_name(str(payload.get("object_text") or "")),
        str(due_at or ""),
    ]
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()


def score_attention(
    *, due_at: datetime | None, impact: int, confidence: float, now: datetime | None = None
) -> tuple[float, list[str]]:
    """Deterministic 0–100 triage score; no model output can override this policy."""
    current = now or datetime.now(UTC)
    reasons: list[str] = []
    urgency = 0.0

    if due_at is not None:
        due = due_at.astimezone(UTC)
        hours_remaining = (due - current).total_seconds() / 3600
        if hours_remaining < 0:
            urgency = 40
            reasons.append("Overdue")
        elif hours_remaining <= 24:
            urgency = 36
            reasons.append("Due within 24 hours")
        elif hours_remaining <= 72:
            urgency = 30
            reasons.append("Due within 3 days")
        elif hours_remaining <= 168:
            urgency = 24
            reasons.append("Due within 7 days")
        elif hours_remaining <= 720:
            urgency = 14
            reasons.append("Due within 30 days")
        else:
            urgency = 5
            reasons.append("Has a future deadline")

    impact_points = max(1, min(5, impact)) * 8
    confidence_points = round(max(0.0, min(1.0, confidence)) * 20, 2)
    reasons.append(f"Impact level {max(1, min(5, impact))}/5")
    reasons.append(f"Evidence confidence {max(0.0, min(1.0, confidence)):.0%}")
    score = min(100.0, round(urgency + impact_points + confidence_points, 2))
    return score, reasons


class ContextEngine:
    def __init__(self, store: ContextStore) -> None:
        self.store = store

    async def ingest(self, user_id: str, request: IngestRequest) -> dict[str, Any]:
        # Validate every claim before writing, so bad evidence cannot leave partial records.
        for candidate in request.facts:
            ensure_evidence_is_grounded(
                request.source.title,
                request.source.content_excerpt,
                candidate.evidence_excerpt,
            )
        for relationship in request.relationships:
            ensure_evidence_is_grounded(
                request.source.title,
                request.source.content_excerpt,
                relationship.evidence_excerpt,
            )

        source_data = request.source.model_dump(mode="json")
        source_data["metadata"] = source_data.get("metadata") or {}
        source_data["content_hash"] = fingerprint_source(
            request.source.title, request.source.content_excerpt
        )
        source = await self.store.upsert_source(user_id, source_data)

        entity_refs: dict[tuple[str, str], dict[str, Any]] = {}

        async def ensure_entity(entity_type: str, name: str, description: str | None = None):
            key = (entity_type, normalize_name(name))
            if key not in entity_refs:
                entity_payload = {
                    "entity_type": entity_type,
                    "canonical_name": name.strip(),
                    "normalized_name": key[1],
                }
                if description:
                    entity_payload["description"] = description
                entity_refs[key] = await self.store.upsert_entity(user_id, entity_payload)
            return entity_refs[key]

        for entity in request.entities:
            await ensure_entity(
                entity.entity_type.value, entity.name, entity.description
            )

        saved_facts: list[dict[str, Any]] = []
        saved_attention: list[dict[str, Any]] = []
        for candidate in request.facts:
            entity = None
            if candidate.entity_name:
                entity = await ensure_entity(
                    candidate.entity_type.value, candidate.entity_name
                )
            payload = {
                "source_id": source["id"],
                "entity_id": entity["id"] if entity else None,
                "fact_type": candidate.fact_type.value,
                "subject": candidate.subject.strip(),
                "predicate": candidate.predicate.strip(),
                "object_text": candidate.object_text,
                "due_at": candidate.due_at.isoformat() if candidate.due_at else None,
                "valid_from": candidate.valid_from.isoformat() if candidate.valid_from else None,
                "valid_until": candidate.valid_until.isoformat() if candidate.valid_until else None,
                "confidence": candidate.confidence,
                "evidence_excerpt": candidate.evidence_excerpt.strip(),
                "review_status": "candidate",
                "reviewed_by_user": False,
            }
            payload["fingerprint"] = fingerprint_fact(payload)
            fact = await self.store.upsert_fact(user_id, payload)
            saved_facts.append(fact)

            should_prioritize = candidate.due_at is not None or candidate.fact_type.value in {
                "deadline", "commitment", "task", "opportunity"
            }
            if should_prioritize:
                score, reasons = score_attention(
                    due_at=candidate.due_at,
                    impact=candidate.impact,
                    confidence=candidate.confidence,
                )
                attention = await self.store.upsert_attention_item(
                    user_id,
                    {
                        "fact_id": fact["id"],
                        "title": candidate.subject.strip(),
                        "due_at": candidate.due_at.isoformat() if candidate.due_at else None,
                        "impact": candidate.impact,
                        "confidence": candidate.confidence,
                        "priority_score": score,
                        "priority_reasons": reasons,
                        "status": "open",
                    },
                )
                saved_attention.append(attention)

        saved_relationships: list[dict[str, Any]] = []
        for relationship in request.relationships:
            from_entity = await ensure_entity(
                relationship.from_type.value, relationship.from_name
            )
            to_entity = await ensure_entity(
                relationship.to_type.value, relationship.to_name
            )
            if from_entity["id"] == to_entity["id"]:
                continue
            saved_relationships.append(
                await self.store.upsert_relationship(
                    user_id,
                    {
                        "source_id": source["id"],
                        "from_entity_id": from_entity["id"],
                        "to_entity_id": to_entity["id"],
                        "relationship_type": relationship.relationship_type.strip(),
                        "confidence": relationship.confidence,
                        "evidence_excerpt": relationship.evidence_excerpt.strip(),
                        "valid_from": (
                            relationship.valid_from.isoformat()
                            if relationship.valid_from else None
                        ),
                        "valid_until": (
                            relationship.valid_until.isoformat()
                            if relationship.valid_until else None
                        ),
                    },
                )
            )

        await self.store.add_ingest_run(
            user_id,
            {
                "source_id": source["id"],
                "provider": request.source.provider.value,
                "status": "completed",
                "facts_created": len(saved_facts),
                "relationships_created": len(saved_relationships),
                "completed_at": datetime.now(UTC).isoformat(),
            },
        )

        return {
            "source": source,
            "facts": saved_facts,
            "relationships": saved_relationships,
            "attention_items": saved_attention,
            "note": "Facts are candidates until you review them. Scores are deterministic triage signals, not model confidence guarantees.",
        }
