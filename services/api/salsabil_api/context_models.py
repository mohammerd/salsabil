from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SourceProvider(StrEnum):
    manual = "manual"
    gmail = "gmail"
    google_calendar = "google_calendar"
    github = "github"
    research = "research"
    web = "web"
    other = "other"


class EntityType(StrEnum):
    person = "person"
    organization = "organization"
    project = "project"
    opportunity = "opportunity"
    event = "event"
    place = "place"
    other = "other"


class FactType(StrEnum):
    deadline = "deadline"
    commitment = "commitment"
    task = "task"
    preference = "preference"
    project_update = "project_update"
    opportunity = "opportunity"
    meeting = "meeting"
    decision = "decision"
    relationship = "relationship"
    other = "other"


class ReviewStatus(StrEnum):
    candidate = "candidate"
    accepted = "accepted"
    rejected = "rejected"
    superseded = "superseded"


class ReviewDecision(StrEnum):
    accepted = "accepted"
    rejected = "rejected"


class SourceInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: SourceProvider
    external_id: str = Field(min_length=1, max_length=512)
    title: str = Field(min_length=1, max_length=500)
    source_url: str | None = Field(default=None, max_length=2048)
    content_excerpt: str = Field(default="", max_length=10000)
    occurred_at: datetime | None = None
    source_updated_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @field_validator("source_url")
    @classmethod
    def validate_http_source_url(cls, value: str | None) -> str | None:
        return validate_source_url(value)

    @field_validator("metadata")
    @classmethod
    def bound_metadata_size(cls, value: dict[str, Any]) -> dict[str, Any]:
        import json

        if len(json.dumps(value, ensure_ascii=False, default=str)) > 5000:
            raise ValueError("Metadata must be 5 KB or smaller.")
        return value

    @field_validator("occurred_at", "source_updated_at")
    @classmethod
    def require_aware_datetimes(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("Datetime values must include a timezone.")
        return value



def validate_source_url(value: str | None) -> str | None:
    if value is None:
        return None
    from urllib.parse import urlsplit

    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Source URLs must use http or https.")
    return value


class EntityInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entity_type: EntityType
    name: str = Field(min_length=1, max_length=300)
    description: str | None = Field(default=None, max_length=1000)


class FactInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fact_type: FactType
    subject: str = Field(min_length=1, max_length=500)
    predicate: str = Field(default="relates_to", min_length=1, max_length=200)
    object_text: str | None = Field(default=None, max_length=2000)
    entity_name: str | None = Field(default=None, max_length=300)
    entity_type: EntityType = EntityType.other
    due_at: datetime | None = None
    valid_from: datetime | None = None
    valid_until: datetime | None = None
    confidence: float = Field(default=0.5, ge=0, le=1)
    evidence_excerpt: str = Field(min_length=1, max_length=1000)
    impact: int = Field(default=3, ge=1, le=5)

    @field_validator("due_at", "valid_from", "valid_until")
    @classmethod
    def require_aware_datetimes(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("Datetime values must include a timezone.")
        return value


class RelationshipInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    from_name: str = Field(min_length=1, max_length=300)
    from_type: EntityType
    relationship_type: str = Field(min_length=1, max_length=120)
    to_name: str = Field(min_length=1, max_length=300)
    to_type: EntityType
    confidence: float = Field(default=0.5, ge=0, le=1)
    evidence_excerpt: str = Field(min_length=1, max_length=1000)
    valid_from: datetime | None = None
    valid_until: datetime | None = None

    @field_validator("valid_from", "valid_until")
    @classmethod
    def require_aware_datetimes(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("Datetime values must include a timezone.")
        return value


class IngestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: SourceInput
    entities: list[EntityInput] = Field(default_factory=list, max_length=100)
    facts: list[FactInput] = Field(default_factory=list, max_length=200)
    relationships: list[RelationshipInput] = Field(default_factory=list, max_length=200)


class FactReviewRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    review_status: ReviewDecision


class SearchResponse(BaseModel):
    query: str
    results: list[dict[str, Any]]
    count: int


class ContextOverview(BaseModel):
    sources: int
    entities: int
    facts: int
    attention_items: int
    open_attention_items: list[dict[str, Any]]
