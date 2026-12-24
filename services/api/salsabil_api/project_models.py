from __future__ import annotations

import re
from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class ProjectStatus(StrEnum):
    active = "active"
    paused = "paused"
    completed = "completed"
    archived = "archived"


class WorkItemType(StrEnum):
    milestone = "milestone"
    task = "task"
    research = "research"
    deliverable = "deliverable"
    review = "review"
    decision = "decision"


class WorkItemStatus(StrEnum):
    proposed = "proposed"
    planned = "planned"
    in_progress = "in_progress"
    blocked = "blocked"
    done = "done"
    cancelled = "cancelled"


class OwnerType(StrEnum):
    user = "user"
    salsabil = "salsabil"
    external = "external"


class DependencyType(StrEnum):
    blocks = "blocks"
    relates_to = "relates_to"


class ActionType(StrEnum):
    send_email = "send_email"
    modify_calendar = "modify_calendar"
    create_file = "create_file"
    update_repository = "update_repository"
    publish_content = "publish_content"
    submit_application = "submit_application"
    place_call = "place_call"
    other = "other"


class ProjectCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=2, max_length=200)
    mission: str = Field(min_length=10, max_length=3000)
    goals: list[str] = Field(default_factory=list, max_length=30)
    success_metrics: list[str] = Field(default_factory=list, max_length=30)
    constraints: list[str] = Field(default_factory=list, max_length=50)
    working_context: dict[str, Any] = Field(default_factory=dict)
    status: ProjectStatus = ProjectStatus.active

    @field_validator("name", "mission")
    @classmethod
    def trim_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("This field cannot be blank.")
        return cleaned


class ProjectUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(default=None, min_length=2, max_length=200)
    mission: str | None = Field(default=None, min_length=10, max_length=3000)
    goals: list[str] | None = Field(default=None, max_length=30)
    success_metrics: list[str] | None = Field(default=None, max_length=30)
    constraints: list[str] | None = Field(default=None, max_length=50)
    working_context: dict[str, Any] | None = None
    status: ProjectStatus | None = None

    @model_validator(mode="after")
    def reject_explicit_nulls(self) -> "ProjectUpdate":
        for name in self.model_fields_set:
            if getattr(self, name) is None:
                raise ValueError(f"{name} cannot be null; omit it to leave the field unchanged.")
        return self


class WorkItemCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    item_type: WorkItemType = WorkItemType.task
    title: str = Field(min_length=2, max_length=300)
    description: str = Field(default="", max_length=6000)
    priority: int = Field(default=3, ge=1, le=5)
    due_at: datetime | None = None
    owner_type: OwnerType = OwnerType.salsabil
    parent_id: str | None = None
    acceptance_criteria: list[str] = Field(default_factory=list, max_length=30)
    status: WorkItemStatus = WorkItemStatus.proposed

    @field_validator("title")
    @classmethod
    def trim_title(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Work item title cannot be blank.")
        return cleaned

    @field_validator("due_at")
    @classmethod
    def require_aware_due_date(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("Due dates must include a timezone.")
        return value


class WorkItemUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=2, max_length=300)
    description: str | None = Field(default=None, max_length=6000)
    status: WorkItemStatus | None = None
    priority: int | None = Field(default=None, ge=1, le=5)
    due_at: datetime | None = None
    owner_type: OwnerType | None = None
    acceptance_criteria: list[str] | None = Field(default=None, max_length=30)
    completion_evidence: list[str] | None = Field(default=None, max_length=30)

    @field_validator("due_at")
    @classmethod
    def require_aware_due_date(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            raise ValueError("Due dates must include a timezone.")
        return value

    @model_validator(mode="after")
    def reject_explicit_nulls(self) -> "WorkItemUpdate":
        for name in self.model_fields_set:
            if name != "due_at" and getattr(self, name) is None:
                raise ValueError(f"{name} cannot be null; omit it to leave the field unchanged.")
        return self


class DependencyCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    depends_on_item_id: str
    dependency_type: DependencyType = DependencyType.blocks


class ActionProposalCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tool_name: str = Field(min_length=1, max_length=120, pattern=r"^[a-zA-Z0-9_.-]+$")
    action_type: ActionType
    summary: str = Field(min_length=5, max_length=1000)
    exact_payload: dict[str, Any] = Field(max_length=100)
    work_item_id: str | None = None
    expires_in_minutes: int = Field(default=15, ge=1, le=60)

    @field_validator("exact_payload")
    @classmethod
    def reject_secrets_and_oversized_payloads(cls, value: dict[str, Any]) -> dict[str, Any]:
        import json

        forbidden = {
            "password", "secret", "api_key", "apikey", "access_token",
            "refresh_token", "authorization", "credential", "private_key",
        }

        def scan(item: Any) -> None:
            if isinstance(item, dict):
                for key, nested in item.items():
                    if str(key).casefold() in forbidden:
                        raise ValueError("Action payloads must not contain credentials or secrets.")
                    scan(nested)
            elif isinstance(item, list):
                for nested in item:
                    scan(nested)

        scan(value)
        if len(json.dumps(value, ensure_ascii=False, default=str)) > 10000:
            raise ValueError("Action payload must be 10 KB or smaller.")
        return value


class ActionDecisionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision: str = Field(pattern="^(approved|rejected)$")
    payload_hash: str = Field(pattern="^[a-f0-9]{64}$")
    rationale: str = Field(default="", max_length=1000)


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.casefold()).strip("-")
    return slug[:100] or "project"




class ProjectSourceRelation(StrEnum):
    context = "context"
    requirement = "requirement"
    decision = "decision"
    evidence = "evidence"
    deliverable = "deliverable"


class ProjectSourceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: str = Field(min_length=1, max_length=100)
    relation: ProjectSourceRelation = ProjectSourceRelation.context
    note: str = Field(default="", max_length=1000)


class ProjectPlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    instruction: str = Field(default="", max_length=3000)
    max_tasks: int = Field(default=15, ge=5, le=30)
    include_existing_work: bool = True
    include_linked_sources: bool = False


class PlanTask(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str = Field(pattern=r"^T[0-9]{1,2}$")
    title: str = Field(min_length=3, max_length=300)
    description: str = Field(default="", max_length=3000)
    item_type: WorkItemType = WorkItemType.task
    priority: int = Field(default=3, ge=1, le=5)
    owner_type: OwnerType = OwnerType.salsabil
    acceptance_criteria: list[str] = Field(min_length=1, max_length=12)
    depends_on: list[str] = Field(default_factory=list, max_length=10)


class ProjectPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    summary: str = Field(min_length=10, max_length=2000)
    milestones: list[str] = Field(min_length=1, max_length=12)
    tasks: list[PlanTask] = Field(min_length=1, max_length=30)
    risks: list[str] = Field(default_factory=list, max_length=20)
    assumptions: list[str] = Field(default_factory=list, max_length=20)
    open_questions: list[str] = Field(default_factory=list, max_length=20)

    @model_validator(mode="after")
    def validate_dependency_graph(self) -> "ProjectPlan":
        by_key = {task.key: task for task in self.tasks}
        if len(by_key) != len(self.tasks):
            raise ValueError("Plan task keys must be unique.")
        for task in self.tasks:
            if task.key in task.depends_on:
                raise ValueError(f"{task.key} cannot depend on itself.")
            missing = set(task.depends_on) - set(by_key)
            if missing:
                raise ValueError(f"{task.key} references unknown dependencies: {sorted(missing)}.")
            if len(task.depends_on) != len(set(task.depends_on)):
                raise ValueError(f"{task.key} contains duplicate dependencies.")

        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(key: str) -> None:
            if key in visiting:
                raise ValueError("The proposed project plan contains a dependency cycle.")
            if key in visited:
                return
            visiting.add(key)
            for dependency in by_key[key].depends_on:
                visit(dependency)
            visiting.remove(key)
            visited.add(key)

        for key in by_key:
            visit(key)
        return self


class PlanAcceptanceRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task_keys: list[str] = Field(min_length=1, max_length=30)

    @field_validator("task_keys")
    @classmethod
    def require_unique_task_keys(cls, value: list[str]) -> list[str]:
        if len(value) != len(set(value)):
            raise ValueError("task_keys must be unique.")
        return value
