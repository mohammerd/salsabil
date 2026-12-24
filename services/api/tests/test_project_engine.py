from __future__ import annotations

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from salsabil_api.auth import AuthContext, get_auth_context
from salsabil_api.main import app
from salsabil_api.project_dependencies import get_project_engine, get_project_planner
from salsabil_api.project_engine import ProjectEngine
from salsabil_api.project_models import PlanTask, ProjectPlan, WorkItemType, OwnerType
from salsabil_api.project_store import InMemoryProjectStore

USER_A = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"
USER_B = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb"


@pytest.fixture
def project_client():
    store = InMemoryProjectStore()
    engine = ProjectEngine(store)

    async def fake_auth() -> AuthContext:
        return AuthContext(user_id=USER_A, access_token="test-only-token")

    async def fake_engine() -> ProjectEngine:
        return engine

    app.dependency_overrides[get_auth_context] = fake_auth
    app.dependency_overrides[get_project_engine] = fake_engine
    try:
        yield TestClient(app), store, engine
    finally:
        app.dependency_overrides.clear()


def project_payload(name: str = "AgroGuardAI") -> dict:
    return {
        "name": name,
        "mission": "Build an evidence-grounded agricultural intelligence platform.",
        "goals": ["Help farmers identify crop problems", "Improve local-language support"],
        "success_metrics": ["Reviewed farmer outcomes", "Lower unsupported-answer rate"],
        "constraints": ["Low-bandwidth environments", "Human review for high-impact advice"],
        "working_context": {"stack": ["Next.js", "FastAPI", "Supabase"]},
    }


def test_create_project_and_list_only_owners_projects(project_client) -> None:
    client, store, _ = project_client
    created = client.post("/v1/projects", json=project_payload())
    assert created.status_code == 201
    project = created.json()
    assert project["slug"] == "agroguardai"
    assert project["status"] == "active"

    listed = client.get("/v1/projects")
    assert listed.status_code == 200
    assert [row["id"] for row in listed.json()["projects"]] == [project["id"]]

    assert store.projects[(USER_A, project["id"])]["mission"].startswith("Build an evidence")


def test_duplicate_project_names_get_distinct_slugs(project_client) -> None:
    client, _, _ = project_client
    first = client.post("/v1/projects", json=project_payload("Atlas Quant")).json()
    second = client.post("/v1/projects", json=project_payload("Atlas Quant")).json()
    assert first["slug"] == "atlas-quant"
    assert second["slug"] == "atlas-quant-2"


def test_work_items_and_dependency_graph(project_client) -> None:
    client, _, _ = project_client
    project = client.post("/v1/projects", json=project_payload()).json()

    first = client.post(
        f"/v1/projects/{project['id']}/work-items",
        json={
            "title": "Collect reviewed agricultural examples",
            "item_type": "research",
            "priority": 5,
            "status": "planned",
            "acceptance_criteria": ["Every example has provenance", "Labels are reviewed"],
        },
    )
    second = client.post(
        f"/v1/projects/{project['id']}/work-items",
        json={"title": "Build the evaluation harness", "item_type": "task", "priority": 4},
    )
    assert first.status_code == 201
    assert second.status_code == 201

    dependency = client.post(
        f"/v1/work-items/{second.json()['id']}/dependencies",
        json={"depends_on_item_id": first.json()["id"], "dependency_type": "blocks"},
    )
    assert dependency.status_code == 201

    detail = client.get(f"/v1/projects/{project['id']}")
    assert detail.status_code == 200
    assert detail.json()["work_summary"]["planned"] == 1
    assert len(detail.json()["dependencies"]) == 1


def test_dependency_cycle_is_rejected(project_client) -> None:
    client, _, _ = project_client
    project = client.post("/v1/projects", json=project_payload()).json()
    first = client.post(
        f"/v1/projects/{project['id']}/work-items",
        json={"title": "Design project schema"},
    ).json()
    second = client.post(
        f"/v1/projects/{project['id']}/work-items",
        json={"title": "Implement project API"},
    ).json()

    initial = client.post(
        f"/v1/work-items/{second['id']}/dependencies",
        json={"depends_on_item_id": first["id"]},
    )
    assert initial.status_code == 201

    cycle = client.post(
        f"/v1/work-items/{first['id']}/dependencies",
        json={"depends_on_item_id": second["id"]},
    )
    assert cycle.status_code == 422
    assert "cycle" in cycle.json()["detail"].lower()


def test_parent_must_belong_to_same_project(project_client) -> None:
    client, _, _ = project_client
    project_a = client.post("/v1/projects", json=project_payload("AgroGuardAI")).json()
    project_b = client.post("/v1/projects", json=project_payload("Atlas Quant")).json()
    parent = client.post(
        f"/v1/projects/{project_a['id']}/work-items",
        json={"title": "Parent item"},
    ).json()

    response = client.post(
        f"/v1/projects/{project_b['id']}/work-items",
        json={"title": "Child item", "parent_id": parent["id"]},
    )
    assert response.status_code == 422


def test_work_status_changes_are_audited_and_terminal_states_stay_terminal(project_client) -> None:
    client, store, _ = project_client
    project = client.post("/v1/projects", json=project_payload()).json()
    item = client.post(
        f"/v1/projects/{project['id']}/work-items",
        json={"title": "Publish the project report"},
    ).json()

    completed = client.patch(
        f"/v1/work-items/{item['id']}",
        json={
            "status": "done",
            "completion_evidence": ["https://example.org/report-release"],
        },
    )
    assert completed.status_code == 200
    assert completed.json()["completed_at"]

    reopening = client.patch(
        f"/v1/work-items/{item['id']}",
        json={"status": "in_progress"},
    )
    assert reopening.status_code == 422
    events = [e for e in store.work_events if e["work_item_id"] == item["id"]]
    assert [e["event_type"] for e in events] == ["created", "status_changed"]


def test_project_data_isolated_between_users(project_client) -> None:
    client, _, engine = project_client
    created = client.post("/v1/projects", json=project_payload()).json()
    assert created
    other = engine.store
    assert awaitable_project_is_missing(other, USER_B, created["id"])


def awaitable_project_is_missing(store, user_id: str, project_id: str) -> bool:
    import asyncio

    return asyncio.run(store.get_project(user_id, project_id)) is None


def test_action_proposal_requires_matching_one_time_approval(project_client) -> None:
    client, _, _ = project_client
    project = client.post("/v1/projects", json=project_payload()).json()
    proposal_response = client.post(
        f"/v1/projects/{project['id']}/action-proposals",
        json={
            "tool_name": "github.create_pull_request",
            "action_type": "update_repository",
            "summary": "Open a pull request with the reviewed implementation.",
            "exact_payload": {
                "title": "Implement project execution engine",
                "base": "main",
                "head": "feat/project-execution-tinker",
            },
            "expires_in_minutes": 15,
        },
    )
    assert proposal_response.status_code == 201
    proposal = proposal_response.json()
    assert proposal["payload_hash"]
    assert proposal["exact_payload"]["base"] == "main"

    wrong_hash = client.post(
        f"/v1/action-proposals/{proposal['id']}/decision",
        json={"decision": "approved", "payload_hash": "0" * 64},
    )
    assert wrong_hash.status_code == 422

    approved = client.post(
        f"/v1/action-proposals/{proposal['id']}/decision",
        json={
            "decision": "approved",
            "payload_hash": proposal["payload_hash"],
            "rationale": "The exact action preview was reviewed.",
        },
    )
    assert approved.status_code == 201
    assert approved.json()["decision"] == "approved"

    duplicate = client.post(
        f"/v1/action-proposals/{proposal['id']}/decision",
        json={"decision": "approved", "payload_hash": proposal["payload_hash"]},
    )
    assert duplicate.status_code == 422


def test_project_update_and_work_item_update_reject_null_status(project_client) -> None:
    client, _, _ = project_client
    project = client.post("/v1/projects", json=project_payload()).json()
    item = client.post(
        f"/v1/projects/{project['id']}/work-items",
        json={"title": "Prepare initial benchmark"},
    ).json()

    invalid_project = client.patch(
        f"/v1/projects/{project['id']}",
        json={"status": None},
    )
    invalid_item = client.patch(
        f"/v1/work-items/{item['id']}",
        json={"status": None},
    )
    assert invalid_project.status_code == 422
    assert invalid_item.status_code == 422



class FakeProjectPlanner:
    model_id = "test-inkling-planner"
    max_tokens = 8192

    def __init__(self) -> None:
        self.last_linked_sources = []

    async def plan(
        self,
        *,
        project,
        existing_work,
        linked_sources,
        instruction,
        max_tasks,
        max_tokens,
    ) -> ProjectPlan:
        self.last_linked_sources = linked_sources
        return ProjectPlan(
            summary=f"Draft a staged plan for {project['name']}.",
            milestones=["Confirm scope", "Implement and verify", "Review release evidence"],
            tasks=[
                PlanTask(
                    key="T1",
                    title="Confirm scope and success criteria",
                    description="Agree project boundaries and measurable outcomes.",
                    item_type=WorkItemType.research,
                    priority=5,
                    owner_type=OwnerType.user,
                    acceptance_criteria=["Owner approves scope", "Success metric is measurable"],
                ),
                PlanTask(
                    key="T2",
                    title="Build the smallest complete workflow",
                    description="Implement one end-to-end project workflow.",
                    item_type=WorkItemType.task,
                    priority=4,
                    owner_type=OwnerType.salsabil,
                    acceptance_criteria=["Automated checks pass", "Evidence is recorded"],
                    depends_on=["T1"],
                ),
            ],
            risks=["Delivery dates are not confirmed."],
            assumptions=["No unlisted resources are assumed."],
            open_questions=["Who approves the initial scope?"],
        )


def test_project_planning_saves_draft_agent_run_without_creating_work_items(
    project_client,
) -> None:
    client, store, _ = project_client

    planner = FakeProjectPlanner()

    async def fake_planner() -> FakeProjectPlanner:
        return planner

    app.dependency_overrides[get_project_planner] = fake_planner
    try:
        project = client.post("/v1/projects", json=project_payload()).json()
        linked = client.post(
            f"/v1/projects/{project['id']}/sources",
            json={
                "source_id": "11111111-1111-4111-8111-111111111111",
                "relation": "requirement",
                "note": "Owner-designated project requirement.",
            },
        )
        assert linked.status_code == 201
        store.project_sources[(USER_A, project["id"], "11111111-1111-4111-8111-111111111111")]["source"] = {
            "title": "Owner-approved project brief",
            "provider": "manual",
            "occurred_at": "2026-12-24T20:00:00+01:00",
            "content_excerpt": "The first release must support low-bandwidth access.",
        }

        response = client.post(
            f"/v1/projects/{project['id']}/plan",
            json={
                "instruction": "Focus on a small first release and include acceptance criteria.",
                "max_tasks": 10,
                "include_existing_work": True,
                "include_linked_sources": True,
            },
        )
        assert response.status_code == 201
        body = response.json()
        assert body["task_status"] == "proposed_only"
        assert body["external_actions_executed"] is False
        assert len(body["plan"]["tasks"]) == 2
        assert body["plan"]["tasks"][1]["depends_on"] == ["T1"]
        assert body["run"]["status"] == "completed"
        assert body["run"]["model_id"] == "test-inkling-planner"
        assert planner.last_linked_sources == [
            {
                "relation": "requirement",
                "title": "Owner-approved project brief",
                "provider": "manual",
                "occurred_at": "2026-12-24T20:00:00+01:00",
                "excerpt": "The first release must support low-bandwidth access.",
            }
        ]
        assert store.work_items == {}

        history = client.get(f"/v1/projects/{project['id']}/agent-runs")
        assert history.status_code == 200
        assert len(history.json()["runs"]) == 1
    finally:
        app.dependency_overrides.pop(get_project_planner, None)


def test_accept_project_plan_creates_proposed_work_and_is_idempotent(
    project_client,
) -> None:
    client, store, _ = project_client

    async def fake_planner() -> FakeProjectPlanner:
        return FakeProjectPlanner()

    app.dependency_overrides[get_project_planner] = fake_planner
    try:
        project = client.post("/v1/projects", json=project_payload()).json()
        planned = client.post(
            f"/v1/projects/{project['id']}/plan",
            json={"instruction": "Make a small, verifiable plan.", "max_tasks": 10},
        ).json()
        run_id = planned["run"]["id"]

        first = client.post(
            f"/v1/projects/{project['id']}/agent-runs/{run_id}/accept",
            json={"task_keys": ["T1", "T2"]},
        )
        assert first.status_code == 201
        body = first.json()
        assert body["status"] == "proposed"
        assert body["external_actions_executed"] is False
        assert body["newly_created_count"] == 2
        assert len(body["work_items"]) == 2
        assert all(row["status"] == "proposed" for row in body["work_items"])
        assert all(row["created_by"] == "agent" for row in body["work_items"])
        assert len(awaitable_dependencies(store, USER_A, project["id"])) == 1

        replay = client.post(
            f"/v1/projects/{project['id']}/agent-runs/{run_id}/accept",
            json={"task_keys": ["T1", "T2"]},
        )
        assert replay.status_code == 201
        assert replay.json()["newly_created_count"] == 0
        assert len(store.work_items) == 2
        assert len(awaitable_dependencies(store, USER_A, project["id"])) == 1
    finally:
        app.dependency_overrides.pop(get_project_planner, None)


def awaitable_dependencies(store, user_id: str, project_id: str) -> list[dict]:
    import asyncio

    return asyncio.run(store.list_dependencies(user_id, project_id))


def test_accept_plan_rejects_missing_prerequisite_and_unknown_task(
    project_client,
) -> None:
    client, _, _ = project_client

    async def fake_planner() -> FakeProjectPlanner:
        return FakeProjectPlanner()

    app.dependency_overrides[get_project_planner] = fake_planner
    try:
        project = client.post("/v1/projects", json=project_payload()).json()
        planned = client.post(
            f"/v1/projects/{project['id']}/plan",
            json={"instruction": "Keep the plan small.", "max_tasks": 10},
        ).json()
        run_id = planned["run"]["id"]

        missing = client.post(
            f"/v1/projects/{project['id']}/agent-runs/{run_id}/accept",
            json={"task_keys": ["T2"]},
        )
        assert missing.status_code == 422
        assert "T1" in missing.json()["detail"]

        unknown = client.post(
            f"/v1/projects/{project['id']}/agent-runs/{run_id}/accept",
            json={"task_keys": ["T9"]},
        )
        assert unknown.status_code == 422
        assert "T9" in unknown.json()["detail"]
    finally:
        app.dependency_overrides.pop(get_project_planner, None)


def test_project_plan_model_rejects_dependency_cycles() -> None:
    from pydantic import ValidationError

    with pytest.raises(ValidationError, match="dependency cycle"):
        ProjectPlan.model_validate({
            "summary": "This plan contains a cycle between its tasks.",
            "milestones": ["Complete tasks"],
            "tasks": [
                {
                    "key": "T1",
                    "title": "First task",
                    "acceptance_criteria": ["First task is complete"],
                    "depends_on": ["T2"],
                },
                {
                    "key": "T2",
                    "title": "Second task",
                    "acceptance_criteria": ["Second task is complete"],
                    "depends_on": ["T1"],
                },
            ],
        })


def test_project_plan_model_rejects_unknown_dependency_keys() -> None:
    from pydantic import ValidationError

    with pytest.raises(ValidationError, match="unknown dependencies"):
        ProjectPlan.model_validate({
            "summary": "This plan references an unknown task.",
            "milestones": ["Complete tasks"],
            "tasks": [
                {
                    "key": "T1",
                    "title": "First task",
                    "acceptance_criteria": ["First task is complete"],
                    "depends_on": ["T9"],
                }
            ],
        })
