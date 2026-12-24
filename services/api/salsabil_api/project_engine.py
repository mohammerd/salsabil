from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime, timedelta
from typing import Any

from salsabil_api.project_models import (
    ProjectCreate,
    PlanAcceptanceRequest,
    ProjectSourceCreate,
    ProjectPlan,
    ProjectPlanRequest,
    ProjectUpdate,
    WorkItemCreate,
    WorkItemUpdate,
    slugify,
)
from salsabil_api.project_store import ProjectStore
from salsabil_api.project_planner import ProjectPlanner


class ProjectEngine:
    """Project state, work graph and immutable action proposal orchestration."""

    def __init__(self, store: ProjectStore) -> None:
        self.store = store

    async def create_project(self, user_id: str, request: ProjectCreate) -> dict[str, Any]:
        payload = request.model_dump(mode="json")
        payload["slug"] = slugify(request.name)
        existing = await self.store.list_projects(user_id)
        slugs = {row["slug"] for row in existing}
        base = payload["slug"]
        suffix = 2
        while payload["slug"] in slugs:
            tail = f"-{suffix}"
            payload["slug"] = f"{base[:100-len(tail)]}{tail}"
            suffix += 1
        return await self.store.create_project(user_id, payload)

    async def update_project(
        self, user_id: str, project_id: str, request: ProjectUpdate
    ) -> dict[str, Any] | None:
        if await self.store.get_project(user_id, project_id) is None:
            return None
        payload = request.model_dump(mode="json", exclude_unset=True)
        if "name" in payload and payload["name"]:
            existing_projects = await self.store.list_projects(user_id)
            slugs = {
                row["slug"] for row in existing_projects if row["id"] != project_id
            }
            base = slugify(payload["name"])
            candidate = base
            suffix = 2
            while candidate in slugs:
                tail = f"-{suffix}"
                candidate = f"{base[:100-len(tail)]}{tail}"
                suffix += 1
            payload["slug"] = candidate
        if payload:
            payload["updated_at"] = datetime.now(UTC).isoformat()
        return await self.store.update_project(user_id, project_id, payload)

    async def project_detail(self, user_id: str, project_id: str) -> dict[str, Any] | None:
        project = await self.store.get_project(user_id, project_id)
        if project is None:
            return None
        items = await self.store.list_work_items(user_id, project_id)
        dependencies = await self.store.list_dependencies(user_id, project_id)
        counts = {status: 0 for status in ("proposed", "planned", "in_progress", "blocked", "done", "cancelled")}
        for item in items:
            counts[item["status"]] = counts.get(item["status"], 0) + 1
        return {
            "project": project,
            "work_items": items,
            "dependencies": dependencies,
            "work_summary": counts,
        }


    async def link_project_source(
        self, user_id: str, project_id: str, request: ProjectSourceCreate
    ) -> dict[str, Any]:
        if await self.store.get_project(user_id, project_id) is None:
            raise LookupError("Project not found.")
        return await self.store.link_project_source(
            user_id,
            project_id,
            {
                "source_id": str(request.source_id),
                "relation": request.relation.value,
                "note": request.note,
            },
        )

    async def list_project_sources(
        self, user_id: str, project_id: str
    ) -> list[dict[str, Any]]:
        if await self.store.get_project(user_id, project_id) is None:
            raise LookupError("Project not found.")
        return await self.store.list_project_sources(user_id, project_id)

    async def create_work_item(
        self, user_id: str, project_id: str, request: WorkItemCreate
    ) -> dict[str, Any]:
        project = await self.store.get_project(user_id, project_id)
        if project is None:
            raise LookupError("Project not found.")
        if request.parent_id:
            parent = await self.store.update_work_item(user_id, request.parent_id, {})
            if parent is None or parent.get("project_id") != project_id:
                raise ValueError("Parent work item must belong to this project.")
        now = datetime.now(UTC).isoformat()
        payload = request.model_dump(mode="json")
        payload.update({
            "created_by": "user",
            "created_at": now,
            "updated_at": now,
            "completed_at": now if request.status.value == "done" else None,
        })
        item = await self.store.create_work_item(user_id, project_id, payload)
        await self.store.add_work_item_event(
            user_id,
            {
                "work_item_id": item["id"],
                "event_type": "created",
                "from_status": None,
                "to_status": request.status.value,
                "summary": "Work item created.",
                "actor_type": "user",
                "metadata": {},
                "created_at": now,
            },
        )
        return item

    async def update_work_item(
        self, user_id: str, item_id: str, request: WorkItemUpdate
    ) -> dict[str, Any] | None:
        existing = await self.store.update_work_item(user_id, item_id, {})
        if existing is None:
            return None
        payload = request.model_dump(mode="json", exclude_unset=True)
        if not payload:
            return existing
        if payload.get("due_at") is None and "due_at" in payload:
            payload["due_at"] = None
        if "status" in payload:
            previous = existing["status"]
            next_status = payload["status"]
            if previous == "done" and next_status != "done":
                raise ValueError("Completed work items cannot be reopened through this endpoint.")
            if previous == "cancelled" and next_status != "cancelled":
                raise ValueError("Cancelled work items cannot be reopened through this endpoint.")
            if next_status == "done":
                payload["completed_at"] = datetime.now(UTC).isoformat()
            elif previous == "done":
                payload["completed_at"] = existing.get("completed_at")
        payload["updated_at"] = datetime.now(UTC).isoformat()
        updated = await self.store.update_work_item(user_id, item_id, payload)
        if updated and "status" in payload and payload["status"] != existing["status"]:
            await self.store.add_work_item_event(
                user_id,
                {
                    "work_item_id": item_id,
                    "event_type": "status_changed",
                    "from_status": existing["status"],
                    "to_status": payload["status"],
                    "summary": f"Status changed from {existing['status']} to {payload['status']}.",
                    "actor_type": "user",
                    "metadata": {},
                    "created_at": datetime.now(UTC).isoformat(),
                },
            )
        return updated

    async def add_dependency(
        self, user_id: str, item_id: str, depends_on_item_id: str, dependency_type: str
    ) -> dict[str, Any]:
        item = await self.store.update_work_item(user_id, item_id, {})
        dependency = await self.store.update_work_item(user_id, depends_on_item_id, {})
        if item is None or dependency is None:
            raise LookupError("Both work items must exist and belong to this owner.")
        if item["project_id"] != dependency["project_id"]:
            raise ValueError("Dependencies must connect work items in the same project.")
        if item_id == depends_on_item_id:
            raise ValueError("A work item cannot depend on itself.")

        existing_dependencies = await self.store.list_dependencies(user_id, item["project_id"])
        graph: dict[str, set[str]] = {}
        for edge in existing_dependencies:
            if edge["dependency_type"] == "blocks":
                graph.setdefault(edge["work_item_id"], set()).add(edge["depends_on_item_id"])

        # Adding A -> B is invalid if B already reaches A.
        pending = [depends_on_item_id]
        visited: set[str] = set()
        while pending:
            current = pending.pop()
            if current == item_id:
                raise ValueError("This dependency would create a cycle.")
            if current in visited:
                continue
            visited.add(current)
            pending.extend(graph.get(current, set()))

        return await self.store.add_dependency(
            user_id,
            item_id,
            {"depends_on_item_id": depends_on_item_id, "dependency_type": dependency_type},
        )

    async def propose_action(
        self,
        user_id: str,
        project_id: str,
        work_item_id: str | None,
        tool_name: str,
        action_type: str,
        summary: str,
        exact_payload: dict[str, Any],
        expires_in_minutes: int,
    ) -> dict[str, Any]:
        project = await self.store.get_project(user_id, project_id)
        if project is None:
            raise LookupError("Project not found.")
        if work_item_id:
            work_item = await self.store.update_work_item(user_id, work_item_id, {})
            if work_item is None or work_item["project_id"] != project_id:
                raise ValueError("The work item must belong to the selected project.")
        canonical = json.dumps(exact_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        payload_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        now = datetime.now(UTC)
        return await self.store.create_action_proposal(
            user_id,
            {
                "project_id": project_id,
                "work_item_id": work_item_id,
                "agent_run_id": None,
                "tool_name": tool_name,
                "action_type": action_type,
                "summary": summary,
                "exact_payload": exact_payload,
                "payload_hash": payload_hash,
                "expires_at": (now + timedelta(minutes=expires_in_minutes)).isoformat(),
                "created_at": now.isoformat(),
            },
        )

    async def decide_action(
        self, user_id: str, proposal_id: str, decision: str, payload_hash: str, rationale: str
    ) -> dict[str, Any]:
        proposal = await self.store.get_action_proposal(user_id, proposal_id)
        if proposal is None:
            raise LookupError("Action proposal not found.")
        now = datetime.now(UTC)
        if await self.store.get_action_decision(user_id, proposal_id):
            raise ValueError("An action decision has already been recorded.")
        expires = datetime.fromisoformat(proposal["expires_at"].replace("Z", "+00:00"))
        if expires <= now:
            raise ValueError("Action proposal has expired.")
        if proposal["payload_hash"] != payload_hash:
            raise ValueError("Approval hash does not match the exact proposed payload.")
        return await self.store.record_action_decision(
            user_id,
            {
                "proposal_id": proposal_id,
                "decision": decision,
                "payload_hash": payload_hash,
                "rationale": rationale,
                "decided_at": now.isoformat(),
            },
        )


    async def plan_project(
        self,
        user_id: str,
        project_id: str,
        request: ProjectPlanRequest,
        planner: ProjectPlanner,
    ) -> dict[str, Any]:
        project = await self.store.get_project(user_id, project_id)
        if project is None:
            raise LookupError("Project not found.")

        existing_work = (
            await self.store.list_work_items(user_id, project_id)
            if request.include_existing_work
            else []
        )
        linked_sources = (
            await self.store.list_project_sources(user_id, project_id)
            if request.include_linked_sources
            else []
        )
        safe_sources = [
            {
                "relation": row.get("relation"),
                "title": (row.get("source") or {}).get("title"),
                "provider": (row.get("source") or {}).get("provider"),
                "occurred_at": (row.get("source") or {}).get("occurred_at"),
                "excerpt": ((row.get("source") or {}).get("content_excerpt") or "")[:2000],
            }
            for row in linked_sources[:20]
            if row.get("source")
        ]
        model_id = planner.model_id
        safe_input = {
            "project": {
                "name": project.get("name"),
                "mission": project.get("mission"),
                "goals": project.get("goals", []),
                "success_metrics": project.get("success_metrics", []),
                "constraints": project.get("constraints", []),
                "working_context": project.get("working_context", {}),
            },
            "existing_work": [
                {
                    "title": item.get("title"),
                    "status": item.get("status"),
                    "priority": item.get("priority"),
                }
                for item in existing_work[:100]
            ],
            "linked_sources": safe_sources,
            "instruction": request.instruction,
            "max_tasks": request.max_tasks,
        }
        input_json = json.dumps(
            safe_input, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        )
        input_hash = hashlib.sha256(input_json.encode("utf-8")).hexdigest()
        now = datetime.now(UTC).isoformat()
        run = await self.store.create_agent_run(
            user_id,
            {
                "project_id": project_id,
                "work_item_id": None,
                "run_type": "planning",
                "status": "running",
                "model_id": model_id,
                "checkpoint_id": None,
                "input_hash": input_hash,
                "input_summary": (
                    f"Draft plan for {project.get('name', 'project')}. "
                    f"Existing work items: {len(existing_work)}. "
                    f"Linked evidence sources included: {len(safe_sources)}."
                )[:3000],
                "output": {},
                "error_code": None,
                "started_at": now,
                "completed_at": None,
                "created_at": now,
            },
        )
        try:
            plan = await planner.plan(
                project=project,
                existing_work=existing_work,
                linked_sources=safe_sources,
                instruction=request.instruction,
                max_tasks=request.max_tasks,
                max_tokens=getattr(planner, "max_tokens", 8192),
            )
            output = plan.model_dump(mode="json")
            completed = await self.store.update_agent_run(
                user_id,
                run["id"],
                {
                    "status": "completed",
                    "output": output,
                    "completed_at": datetime.now(UTC).isoformat(),
                },
            )
            return {
                "run": completed or run,
                "plan": output,
                "task_status": "proposed_only",
                "external_actions_executed": False,
                "note": (
                    "This is a draft plan. Review it before creating work items. "
                    "Nothing has been executed or externally committed."
                ),
            }
        except Exception as exc:
            await self.store.update_agent_run(
                user_id,
                run["id"],
                {
                    "status": "failed",
                    "error_code": type(exc).__name__[:100],
                    "completed_at": datetime.now(UTC).isoformat(),
                },
            )
            raise

    async def list_planning_runs(
        self, user_id: str, project_id: str, limit: int = 20
    ) -> list[dict[str, Any]]:
        project = await self.store.get_project(user_id, project_id)
        if project is None:
            raise LookupError("Project not found.")
        return await self.store.list_agent_runs(user_id, project_id, limit)


    async def accept_project_plan(
        self,
        user_id: str,
        project_id: str,
        run_id: str,
        request: PlanAcceptanceRequest,
    ) -> dict[str, Any]:
        project = await self.store.get_project(user_id, project_id)
        if project is None:
            raise LookupError("Project not found.")

        run = await self.store.get_agent_run(user_id, run_id)
        if run is None or run.get("project_id") != project_id:
            raise LookupError("Planning run not found for this project.")
        if run.get("run_type") != "planning" or run.get("status") != "completed":
            raise ValueError("Only completed planning runs can be accepted.")
        try:
            plan = ProjectPlan.model_validate(run.get("output") or {})
        except Exception as exc:
            raise ValueError("The stored planning run does not contain a valid plan.") from exc

        tasks_by_key = {task.key: task for task in plan.tasks}
        requested = set(request.task_keys)
        unknown = requested - set(tasks_by_key)
        if unknown:
            raise ValueError(f"Unknown task keys: {', '.join(sorted(unknown))}.")

        previous_items = await self.store.list_planned_work_items(user_id, run_id)
        existing_by_key = {
            row["source_plan_task_key"]: row
            for row in previous_items
            if row.get("source_plan_task_key")
        }
        selected_or_existing = requested | set(existing_by_key)
        for key in requested:
            missing_dependencies = set(tasks_by_key[key].depends_on) - selected_or_existing
            if missing_dependencies:
                raise ValueError(
                    f"{key} depends on tasks not yet accepted: "
                    f"{', '.join(sorted(missing_dependencies))}."
                )

        now = datetime.now(UTC).isoformat()
        newly_created: list[dict[str, Any]] = []
        all_by_key = dict(existing_by_key)

        for key in request.task_keys:
            task = tasks_by_key[key]
            if key in existing_by_key:
                continue
            item = await self.store.create_planned_work_item(
                user_id,
                {
                    "project_id": project_id,
                    "source_agent_run_id": run_id,
                    "source_plan_task_key": key,
                    "parent_id": None,
                    "item_type": task.item_type.value,
                    "title": task.title,
                    "description": task.description,
                    "status": "proposed",
                    "priority": task.priority,
                    "due_at": None,
                    "owner_type": task.owner_type.value,
                    "acceptance_criteria": task.acceptance_criteria,
                    "completion_evidence": [],
                    "created_by": "agent",
                    "created_at": now,
                    "updated_at": now,
                    "completed_at": None,
                },
            )
            all_by_key[key] = item
            newly_created.append(item)

        dependency_count = 0
        for key in request.task_keys:
            task = tasks_by_key[key]
            item = all_by_key[key]
            for dependency_key in task.depends_on:
                dependency = all_by_key.get(dependency_key)
                if dependency is None:
                    raise ValueError(
                        f"{key} depends on {dependency_key}; accept that prerequisite first."
                    )
                await self.store.add_dependency(
                    user_id,
                    item["id"],
                    {
                        "depends_on_item_id": dependency["id"],
                        "dependency_type": "blocks",
                    },
                )
                dependency_count += 1

        for item in newly_created:
            await self.store.add_work_item_event(
                user_id,
                {
                    "work_item_id": item["id"],
                    "event_type": "plan_task_accepted",
                    "from_status": None,
                    "to_status": "proposed",
                    "summary": "A user accepted this task from a Salsabil planning run.",
                    "actor_type": "user",
                    "metadata": {
                        "agent_run_id": run_id,
                        "plan_task_key": item["source_plan_task_key"],
                    },
                    "created_at": now,
                },
            )

        accepted = await self.store.list_planned_work_items(user_id, run_id)
        return {
            "project_id": project_id,
            "agent_run_id": run_id,
            "accepted_task_keys": sorted(
                row["source_plan_task_key"] for row in accepted
            ),
            "newly_created_count": len(newly_created),
            "work_items": accepted,
            "dependencies_processed": dependency_count,
            "status": "proposed",
            "external_actions_executed": False,
            "note": "Accepted plan tasks are proposed work items only. No external action was executed.",
        }
