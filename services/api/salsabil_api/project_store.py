from __future__ import annotations

from threading import RLock
from typing import Any, Protocol
from uuid import uuid4

import httpx


class ProjectStore(Protocol):
    async def create_project(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]: ...
    async def list_projects(self, user_id: str) -> list[dict[str, Any]]: ...
    async def get_project(self, user_id: str, project_id: str) -> dict[str, Any] | None: ...
    async def update_project(self, user_id: str, project_id: str, payload: dict[str, Any]) -> dict[str, Any] | None: ...
    async def link_project_source(self, user_id: str, project_id: str, payload: dict[str, Any]) -> dict[str, Any]: ...
    async def list_project_sources(self, user_id: str, project_id: str) -> list[dict[str, Any]]: ...
    async def create_work_item(self, user_id: str, project_id: str, payload: dict[str, Any]) -> dict[str, Any]: ...
    async def list_work_items(self, user_id: str, project_id: str) -> list[dict[str, Any]]: ...
    async def update_work_item(self, user_id: str, item_id: str, payload: dict[str, Any]) -> dict[str, Any] | None: ...
    async def add_dependency(self, user_id: str, item_id: str, payload: dict[str, Any]) -> dict[str, Any]: ...
    async def list_dependencies(self, user_id: str, project_id: str) -> list[dict[str, Any]]: ...
    async def add_work_item_event(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]: ...
    async def create_agent_run(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]: ...
    async def update_agent_run(self, user_id: str, run_id: str, payload: dict[str, Any]) -> dict[str, Any] | None: ...
    async def list_agent_runs(self, user_id: str, project_id: str, limit: int) -> list[dict[str, Any]]: ...
    async def get_agent_run(self, user_id: str, run_id: str) -> dict[str, Any] | None: ...
    async def list_planned_work_items(self, user_id: str, run_id: str) -> list[dict[str, Any]]: ...
    async def create_planned_work_item(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]: ...
    async def create_action_proposal(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]: ...
    async def get_action_proposal(self, user_id: str, proposal_id: str) -> dict[str, Any] | None: ...
    async def get_action_decision(self, user_id: str, proposal_id: str) -> dict[str, Any] | None: ...
    async def record_action_decision(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]: ...


class SupabaseProjectStore:
    """PostgREST project store authenticated with the owner's JWT."""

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
            raise RuntimeError("Project data service is temporarily unavailable.") from exc
        if response.status_code >= 400:
            raise RuntimeError(f"Project data request failed ({response.status_code}).")
        if not response.content:
            return None
        try:
            return response.json()
        except ValueError:
            return None

    async def _insert(self, table: str, payload: dict[str, Any]) -> dict[str, Any]:
        result = await self._request(
            "POST", table, body=payload, prefer="return=representation"
        )
        if not isinstance(result, list) or not result:
            raise RuntimeError(f"Project data service did not return the saved {table} record.")
        return result[0]

    async def _upsert(
        self, table: str, conflict: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        result = await self._request(
            "POST",
            table,
            params={"on_conflict": conflict},
            body=payload,
            prefer="resolution=merge-duplicates,return=representation",
        )
        if not isinstance(result, list) or not result:
            raise RuntimeError(f"Project data service did not return the saved {table} record.")
        return result[0]

    async def _patch(
        self, table: str, user_id: str, record_id: str, payload: dict[str, Any]
    ) -> dict[str, Any] | None:
        result = await self._request(
            "PATCH",
            table,
            params={"id": f"eq.{record_id}", "user_id": f"eq.{user_id}", "select": "*"},
            body=payload,
            prefer="return=representation",
        )
        return result[0] if isinstance(result, list) and result else None

    async def create_project(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._insert("projects", {"user_id": user_id, **payload})

    async def list_projects(self, user_id: str) -> list[dict[str, Any]]:
        rows = await self._request(
            "GET", "projects",
            params={"select": "*", "user_id": f"eq.{user_id}", "order": "updated_at.desc"},
        )
        return rows if isinstance(rows, list) else []

    async def get_project(self, user_id: str, project_id: str) -> dict[str, Any] | None:
        rows = await self._request(
            "GET", "projects",
            params={"select": "*", "id": f"eq.{project_id}", "user_id": f"eq.{user_id}", "limit": "1"},
        )
        return rows[0] if isinstance(rows, list) and rows else None

    async def update_project(
        self, user_id: str, project_id: str, payload: dict[str, Any]
    ) -> dict[str, Any] | None:
        if not payload:
            return await self.get_project(user_id, project_id)
        return await self._patch("projects", user_id, project_id, payload)

    async def link_project_source(
        self, user_id: str, project_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        return await self._upsert(
            "project_sources",
            "user_id,project_id,source_id",
            {"user_id": user_id, "project_id": project_id, **payload},
        )

    async def list_project_sources(
        self, user_id: str, project_id: str
    ) -> list[dict[str, Any]]:
        links = await self._request(
            "GET", "project_sources",
            params={
                "select": "id,source_id,relation,note,created_at",
                "user_id": f"eq.{user_id}",
                "project_id": f"eq.{project_id}",
                "order": "created_at.desc",
            },
        )
        results = []
        for link in links if isinstance(links, list) else []:
            sources = await self._request(
                "GET", "context_sources",
                params={
                    "select": "id,provider,title,content_excerpt,occurred_at,source_updated_at,source_url",
                    "id": f"eq.{link['source_id']}",
                    "user_id": f"eq.{user_id}",
                    "limit": "1",
                },
            )
            results.append({
                **link,
                "source": sources[0] if isinstance(sources, list) and sources else None,
            })
        return results

    async def create_work_item(
        self, user_id: str, project_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        return await self._insert(
            "work_items", {"user_id": user_id, "project_id": project_id, **payload}
        )

    async def list_work_items(self, user_id: str, project_id: str) -> list[dict[str, Any]]:
        rows = await self._request(
            "GET", "work_items",
            params={
                "select": "*", "user_id": f"eq.{user_id}", "project_id": f"eq.{project_id}",
                "order": "priority.desc,due_at.asc.nullslast,created_at.asc",
            },
        )
        return rows if isinstance(rows, list) else []

    async def update_work_item(
        self, user_id: str, item_id: str, payload: dict[str, Any]
    ) -> dict[str, Any] | None:
        if not payload:
            rows = await self._request(
                "GET", "work_items",
                params={"select": "*", "id": f"eq.{item_id}", "user_id": f"eq.{user_id}", "limit": "1"},
            )
            return rows[0] if isinstance(rows, list) and rows else None
        return await self._patch("work_items", user_id, item_id, payload)

    async def add_dependency(
        self, user_id: str, item_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        return await self._upsert(
            "work_item_dependencies",
            "user_id,work_item_id,depends_on_item_id,dependency_type",
            {"user_id": user_id, "work_item_id": item_id, **payload},
        )

    async def list_dependencies(self, user_id: str, project_id: str) -> list[dict[str, Any]]:
        items = await self._request(
            "GET", "work_items",
            params={"select": "id", "user_id": f"eq.{user_id}", "project_id": f"eq.{project_id}"},
        )
        item_ids = [row["id"] for row in items or []]
        if not item_ids:
            return []
        rows: list[dict[str, Any]] = []
        for item_id in item_ids:
            result = await self._request(
                "GET", "work_item_dependencies",
                params={"select": "*", "user_id": f"eq.{user_id}", "work_item_id": f"eq.{item_id}"},
            )
            rows.extend(result if isinstance(result, list) else [])
        return rows

    async def add_work_item_event(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._insert("work_item_events", {"user_id": user_id, **payload})

    async def create_agent_run(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._insert("agent_runs", {"user_id": user_id, **payload})

    async def update_agent_run(
        self, user_id: str, run_id: str, payload: dict[str, Any]
    ) -> dict[str, Any] | None:
        return await self._patch("agent_runs", user_id, run_id, payload)

    async def list_agent_runs(
        self, user_id: str, project_id: str, limit: int
    ) -> list[dict[str, Any]]:
        rows = await self._request(
            "GET", "agent_runs",
            params={
                "select": "*", "user_id": f"eq.{user_id}",
                "project_id": f"eq.{project_id}",
                "order": "created_at.desc", "limit": str(limit),
            },
        )
        return rows if isinstance(rows, list) else []

    async def get_agent_run(self, user_id: str, run_id: str) -> dict[str, Any] | None:
        rows = await self._request(
            "GET", "agent_runs",
            params={
                "select": "*", "id": f"eq.{run_id}",
                "user_id": f"eq.{user_id}", "limit": "1",
            },
        )
        return rows[0] if isinstance(rows, list) and rows else None

    async def list_planned_work_items(
        self, user_id: str, run_id: str
    ) -> list[dict[str, Any]]:
        rows = await self._request(
            "GET", "work_items",
            params={
                "select": "*", "user_id": f"eq.{user_id}",
                "source_agent_run_id": f"eq.{run_id}",
                "order": "created_at.asc",
            },
        )
        return rows if isinstance(rows, list) else []

    async def create_planned_work_item(
        self, user_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        return await self._upsert(
            "work_items",
            "user_id,source_agent_run_id,source_plan_task_key",
            {"user_id": user_id, **payload},
        )

    async def create_action_proposal(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        return await self._insert("action_proposals", {"user_id": user_id, **payload})

    async def get_action_proposal(self, user_id: str, proposal_id: str) -> dict[str, Any] | None:
        rows = await self._request(
            "GET", "action_proposals",
            params={"select": "*", "id": f"eq.{proposal_id}", "user_id": f"eq.{user_id}", "limit": "1"},
        )
        return rows[0] if isinstance(rows, list) and rows else None

    async def get_action_decision(self, user_id: str, proposal_id: str) -> dict[str, Any] | None:
        rows = await self._request(
            "GET", "action_decisions",
            params={
                "select": "*", "proposal_id": f"eq.{proposal_id}",
                "user_id": f"eq.{user_id}", "limit": "1",
            },
        )
        return rows[0] if isinstance(rows, list) and rows else None

    async def record_action_decision(
        self, user_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        return await self._insert("action_decisions", {"user_id": user_id, **payload})


class InMemoryProjectStore:
    """Per-user local store for tests and non-production development only."""

    def __init__(self) -> None:
        self.projects: dict[tuple[str, str], dict[str, Any]] = {}
        self.project_sources: dict[tuple[str, str, str], dict[str, Any]] = {}
        self.work_items: dict[tuple[str, str], dict[str, Any]] = {}
        self.dependencies: dict[tuple[str, str, str, str], dict[str, Any]] = {}
        self.work_events: list[dict[str, Any]] = []
        self.agent_runs: dict[tuple[str, str], dict[str, Any]] = {}
        self.action_proposals: dict[tuple[str, str], dict[str, Any]] = {}
        self.action_decisions: dict[tuple[str, str], dict[str, Any]] = {}
        self._lock = RLock()

    async def create_project(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        saved = {"id": str(uuid4()), "user_id": user_id, **payload}
        with self._lock:
            self.projects[(user_id, saved["id"])] = saved
        return saved.copy()

    async def list_projects(self, user_id: str) -> list[dict[str, Any]]:
        with self._lock:
            rows = [v.copy() for (owner, _), v in self.projects.items() if owner == user_id]
        return sorted(rows, key=lambda row: row.get("updated_at", ""), reverse=True)

    async def get_project(self, user_id: str, project_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self.projects.get((user_id, project_id))
            return row.copy() if row else None

    async def update_project(
        self, user_id: str, project_id: str, payload: dict[str, Any]
    ) -> dict[str, Any] | None:
        with self._lock:
            key = (user_id, project_id)
            row = self.projects.get(key)
            if row is None:
                return None
            updated = {**row, **payload}
            self.projects[key] = updated
            return updated.copy()

    async def link_project_source(
        self, user_id: str, project_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        if await self.get_project(user_id, project_id) is None:
            raise RuntimeError("Project not found for this owner.")
        key = (user_id, project_id, payload["source_id"])
        with self._lock:
            existing = self.project_sources.get(key)
            saved = existing or {
                "id": str(uuid4()),
                "user_id": user_id,
                "project_id": project_id,
                **payload,
            }
            self.project_sources[key] = saved
            return saved.copy()

    async def list_project_sources(
        self, user_id: str, project_id: str
    ) -> list[dict[str, Any]]:
        with self._lock:
            return [
                row.copy()
                for (owner, project, _), row in self.project_sources.items()
                if owner == user_id and project == project_id
            ]

    async def create_work_item(
        self, user_id: str, project_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        if (user_id, project_id) not in self.projects:
            raise RuntimeError("Project not found for this owner.")
        saved = {"id": str(uuid4()), "user_id": user_id, "project_id": project_id, **payload}
        with self._lock:
            self.work_items[(user_id, saved["id"])] = saved
        return saved.copy()

    async def list_work_items(self, user_id: str, project_id: str) -> list[dict[str, Any]]:
        with self._lock:
            rows = [
                v.copy() for (owner, _), v in self.work_items.items()
                if owner == user_id and v["project_id"] == project_id
            ]
        rows.sort(key=lambda row: (-row.get("priority", 3), row.get("due_at") or "9999", row.get("created_at", "")))
        return rows

    async def update_work_item(
        self, user_id: str, item_id: str, payload: dict[str, Any]
    ) -> dict[str, Any] | None:
        with self._lock:
            key = (user_id, item_id)
            row = self.work_items.get(key)
            if row is None:
                return None
            updated = {**row, **payload}
            self.work_items[key] = updated
            return updated.copy()

    async def add_dependency(
        self, user_id: str, item_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        target = self.work_items.get((user_id, item_id))
        dependency_id = payload["depends_on_item_id"]
        dependency = self.work_items.get((user_id, dependency_id))
        if not target or not dependency:
            raise RuntimeError("Both work items must belong to this owner.")
        key = (user_id, item_id, dependency_id, payload["dependency_type"])
        with self._lock:
            row = self.dependencies.get(key)
            saved = row or {"id": str(uuid4()), "user_id": user_id, "work_item_id": item_id, **payload}
            self.dependencies[key] = saved
            return saved.copy()

    async def list_dependencies(self, user_id: str, project_id: str) -> list[dict[str, Any]]:
        item_ids = {
            item["id"] for item in await self.list_work_items(user_id, project_id)
        }
        with self._lock:
            return [
                row.copy() for (owner, item_id, _, _), row in self.dependencies.items()
                if owner == user_id and item_id in item_ids
            ]

    async def add_work_item_event(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        saved = {"id": str(uuid4()), "user_id": user_id, **payload}
        with self._lock:
            self.work_events.append(saved)
        return saved.copy()

    async def create_agent_run(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        saved = {"id": str(uuid4()), "user_id": user_id, **payload}
        with self._lock:
            self.agent_runs[(user_id, saved["id"])] = saved
        return saved.copy()

    async def update_agent_run(
        self, user_id: str, run_id: str, payload: dict[str, Any]
    ) -> dict[str, Any] | None:
        with self._lock:
            key = (user_id, run_id)
            row = self.agent_runs.get(key)
            if row is None:
                return None
            updated = {**row, **payload}
            self.agent_runs[key] = updated
            return updated.copy()

    async def list_agent_runs(
        self, user_id: str, project_id: str, limit: int
    ) -> list[dict[str, Any]]:
        with self._lock:
            rows = [
                row.copy() for (owner, _), row in self.agent_runs.items()
                if owner == user_id and row.get("project_id") == project_id
            ]
        return sorted(rows, key=lambda row: row.get("created_at", ""), reverse=True)[:limit]

    async def get_agent_run(self, user_id: str, run_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self.agent_runs.get((user_id, run_id))
            return row.copy() if row else None

    async def list_planned_work_items(
        self, user_id: str, run_id: str
    ) -> list[dict[str, Any]]:
        with self._lock:
            rows = [
                row.copy() for (owner, _), row in self.work_items.items()
                if owner == user_id and row.get("source_agent_run_id") == run_id
            ]
        return sorted(rows, key=lambda row: row.get("created_at", ""))

    async def create_planned_work_item(
        self, user_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        run_id = payload["source_agent_run_id"]
        task_key = payload["source_plan_task_key"]
        with self._lock:
            existing = next(
                (
                    row for (owner, _), row in self.work_items.items()
                    if owner == user_id
                    and row.get("source_agent_run_id") == run_id
                    and row.get("source_plan_task_key") == task_key
                ),
                None,
            )
            if existing:
                return existing.copy()
            saved = {"id": str(uuid4()), "user_id": user_id, **payload}
            self.work_items[(user_id, saved["id"])] = saved
            return saved.copy()

    async def create_action_proposal(self, user_id: str, payload: dict[str, Any]) -> dict[str, Any]:
        saved = {"id": str(uuid4()), "user_id": user_id, **payload}
        with self._lock:
            self.action_proposals[(user_id, saved["id"])] = saved
        return saved.copy()

    async def get_action_proposal(self, user_id: str, proposal_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self.action_proposals.get((user_id, proposal_id))
            return row.copy() if row else None

    async def get_action_decision(self, user_id: str, proposal_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self.action_decisions.get((user_id, proposal_id))
            return row.copy() if row else None

    async def record_action_decision(
        self, user_id: str, payload: dict[str, Any]
    ) -> dict[str, Any]:
        proposal = self.action_proposals.get((user_id, payload["proposal_id"]))
        if not proposal:
            raise RuntimeError("Action proposal not found for this owner.")
        if proposal["expires_at"] <= payload["decided_at"]:
            raise RuntimeError("Action proposal has expired.")
        if proposal["payload_hash"] != payload["payload_hash"]:
            raise RuntimeError("Action decision does not match the exact proposed payload.")
        key = (user_id, payload["proposal_id"])
        with self._lock:
            if key in self.action_decisions:
                raise RuntimeError("An action decision has already been recorded.")
            saved = {"id": str(uuid4()), "user_id": user_id, **payload}
            self.action_decisions[key] = saved
            return saved.copy()
