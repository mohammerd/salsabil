from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status

from salsabil_api.auth import AuthContext, get_auth_context
from salsabil_api.project_dependencies import get_project_engine, get_project_planner
from salsabil_api.project_engine import ProjectEngine
from salsabil_api.project_planner import ProjectPlanner
from salsabil_api.project_models import (
    ActionDecisionCreate,
    ActionProposalCreate,
    DependencyCreate,
    PlanAcceptanceRequest,
    ProjectCreate,
    ProjectSourceCreate,
    ProjectPlanRequest,
    ProjectUpdate,
    WorkItemCreate,
    WorkItemUpdate,
)

router = APIRouter(tags=["project-engine"])


@router.post("/v1/projects", status_code=status.HTTP_201_CREATED)
async def create_project(
    request: ProjectCreate,
    auth: AuthContext = Depends(get_auth_context),
    engine: ProjectEngine = Depends(get_project_engine),
):
    return await engine.create_project(auth.user_id, request)


@router.get("/v1/projects")
async def list_projects(
    auth: AuthContext = Depends(get_auth_context),
    engine: ProjectEngine = Depends(get_project_engine),
):
    return {"projects": await engine.store.list_projects(auth.user_id)}


@router.get("/v1/projects/{project_id}")
async def get_project(
    project_id: str,
    auth: AuthContext = Depends(get_auth_context),
    engine: ProjectEngine = Depends(get_project_engine),
):
    result = await engine.project_detail(auth.user_id, project_id)
    if result is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return result


@router.patch("/v1/projects/{project_id}")
async def update_project(
    project_id: str,
    request: ProjectUpdate,
    auth: AuthContext = Depends(get_auth_context),
    engine: ProjectEngine = Depends(get_project_engine),
):
    try:
        result = await engine.update_project(auth.user_id, project_id, request)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return result


@router.post("/v1/projects/{project_id}/sources", status_code=status.HTTP_201_CREATED)
async def link_project_source(
    project_id: str,
    request: ProjectSourceCreate,
    auth: AuthContext = Depends(get_auth_context),
    engine: ProjectEngine = Depends(get_project_engine),
):
    try:
        return await engine.link_project_source(auth.user_id, project_id, request)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=422, detail="The source could not be linked to this project.") from exc


@router.get("/v1/projects/{project_id}/sources")
async def list_project_sources(
    project_id: str,
    auth: AuthContext = Depends(get_auth_context),
    engine: ProjectEngine = Depends(get_project_engine),
):
    try:
        sources = await engine.list_project_sources(auth.user_id, project_id)
        return {"sources": sources}
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/v1/projects/{project_id}/plan", status_code=status.HTTP_201_CREATED)
async def plan_project(
    project_id: str,
    request: ProjectPlanRequest,
    auth: AuthContext = Depends(get_auth_context),
    engine: ProjectEngine = Depends(get_project_engine),
    planner: ProjectPlanner = Depends(get_project_planner),
):
    try:
        return await engine.plan_project(auth.user_id, project_id, request, planner)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/v1/projects/{project_id}/agent-runs")
async def list_agent_runs(
    project_id: str,
    limit: int = Query(default=20, ge=1, le=100),
    auth: AuthContext = Depends(get_auth_context),
    engine: ProjectEngine = Depends(get_project_engine),
):
    try:
        runs = await engine.list_planning_runs(auth.user_id, project_id, limit)
        return {"runs": runs}
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post(
    "/v1/projects/{project_id}/agent-runs/{run_id}/accept",
    status_code=status.HTTP_201_CREATED,
)
async def accept_project_plan(
    project_id: str,
    run_id: str,
    request: PlanAcceptanceRequest,
    auth: AuthContext = Depends(get_auth_context),
    engine: ProjectEngine = Depends(get_project_engine),
):
    try:
        return await engine.accept_project_plan(
            auth.user_id, project_id, run_id, request
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/v1/projects/{project_id}/work-items", status_code=status.HTTP_201_CREATED)
async def create_work_item(
    project_id: str,
    request: WorkItemCreate,
    auth: AuthContext = Depends(get_auth_context),
    engine: ProjectEngine = Depends(get_project_engine),
):
    try:
        return await engine.create_work_item(auth.user_id, project_id, request)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/v1/projects/{project_id}/work-items")
async def list_work_items(
    project_id: str,
    auth: AuthContext = Depends(get_auth_context),
    engine: ProjectEngine = Depends(get_project_engine),
):
    project = await engine.store.get_project(auth.user_id, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return {
        "work_items": await engine.store.list_work_items(auth.user_id, project_id),
        "dependencies": await engine.store.list_dependencies(auth.user_id, project_id),
    }


@router.patch("/v1/work-items/{item_id}")
async def update_work_item(
    item_id: str,
    request: WorkItemUpdate,
    auth: AuthContext = Depends(get_auth_context),
    engine: ProjectEngine = Depends(get_project_engine),
):
    try:
        result = await engine.update_work_item(auth.user_id, item_id, request)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="Work item not found.")
    return result


@router.post("/v1/work-items/{item_id}/dependencies", status_code=status.HTTP_201_CREATED)
async def create_dependency(
    item_id: str,
    request: DependencyCreate,
    auth: AuthContext = Depends(get_auth_context),
    engine: ProjectEngine = Depends(get_project_engine),
):
    try:
        return await engine.add_dependency(
            auth.user_id,
            item_id,
            request.depends_on_item_id,
            request.dependency_type.value,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/v1/projects/{project_id}/action-proposals", status_code=status.HTTP_201_CREATED)
async def create_action_proposal(
    project_id: str,
    request: ActionProposalCreate,
    auth: AuthContext = Depends(get_auth_context),
    engine: ProjectEngine = Depends(get_project_engine),
):
    try:
        return await engine.propose_action(
            user_id=auth.user_id,
            project_id=project_id,
            work_item_id=request.work_item_id,
            tool_name=request.tool_name,
            action_type=request.action_type.value,
            summary=request.summary,
            exact_payload=request.exact_payload,
            expires_in_minutes=request.expires_in_minutes,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/v1/action-proposals/{proposal_id}/decision", status_code=status.HTTP_201_CREATED)
async def decide_action_proposal(
    proposal_id: str,
    request: ActionDecisionCreate,
    auth: AuthContext = Depends(get_auth_context),
    engine: ProjectEngine = Depends(get_project_engine),
):
    try:
        return await engine.decide_action(
            user_id=auth.user_id,
            proposal_id=proposal_id,
            decision=request.decision,
            payload_hash=request.payload_hash,
            rationale=request.rationale,
        )
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
