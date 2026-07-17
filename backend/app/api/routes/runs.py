from __future__ import annotations

from fastapi import APIRouter, Depends, Header, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import User, Workspace
from app.rbac import require_permission
from app.schemas.collab import CommentCreate, CommentRead
from app.schemas.common import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, Page, build_page
from app.schemas.policy import VerdictRead
from app.schemas.run import RunRead, RunRecord, RunRecordResponse
from app.security import get_current_user
from app.services import comments as comments_service
from app.services import runs as runs_service

router = APIRouter()


@router.post(
    "/record",
    response_model=RunRecordResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record an agent execution and evaluate policies",
)
async def record_run(
    payload: RunRecord,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    ctx: tuple[User, Workspace, object] = Depends(require_permission("runs:write")),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
) -> RunRecordResponse:
    _, workspace, _ = ctx
    run, verdicts = await runs_service.record_run(
        session,
        user.id,
        payload,
        idempotency_key=idempotency_key,
        workspace=workspace,
    )
    return RunRecordResponse(
        run=RunRead.model_validate(run),
        policy_passed=run.policy_passed,
        violation_count=run.violation_count,
        verdicts=[VerdictRead(**v.__dict__) for v in verdicts],
    )


@router.get(
    "",
    response_model=Page[RunRead],
    summary="List runs with filters",
    dependencies=[Depends(require_permission("runs:read"))],
)
async def list_runs(
    agent_id: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    only_violations: bool = Query(default=False),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> Page[RunRead]:
    runs, total = await runs_service.list_runs(
        session,
        user.id,
        agent_id=agent_id,
        status_filter=status_filter,
        only_violations=only_violations,
        limit=limit,
        offset=offset,
    )
    return build_page(
        [RunRead.model_validate(r) for r in runs],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{run_id}",
    response_model=RunRead,
    summary="Get a run",
    dependencies=[Depends(require_permission("runs:read"))],
)
async def get_run(
    run_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> RunRead:
    run = await runs_service.get_run(session, user.id, run_id)
    return RunRead.model_validate(run)


@router.get(
    "/{run_id}/evaluations",
    response_model=list[VerdictRead],
    summary="Run policy evaluations",
    dependencies=[Depends(require_permission("runs:read"))],
)
async def run_evaluations(
    run_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[VerdictRead]:
    await runs_service.get_run(session, user.id, run_id)
    evals = await runs_service.evaluations_for_run(session, run_id)
    return [
        VerdictRead(
            policy_id=e.policy_id,
            policy_type=e.policy_type,
            passed=e.passed,
            severity=e.severity,
            message=e.message,
            details=e.details,
        )
        for e in evals
    ]


@router.get(
    "/{run_id}/comments",
    response_model=Page[CommentRead],
    summary="List run comments",
    dependencies=[Depends(require_permission("runs:read"))],
)
async def list_comments(
    run_id: str,
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> Page[CommentRead]:
    await runs_service.get_run(session, user.id, run_id)
    comments, total = await comments_service.list_comments(
        session, run_id, limit=limit, offset=offset
    )
    return build_page(
        [CommentRead.model_validate(c) for c in comments],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post(
    "/{run_id}/comments",
    response_model=CommentRead,
    status_code=status.HTTP_201_CREATED,
    summary="Add a comment to a run",
    dependencies=[Depends(require_permission("runs:write"))],
)
async def add_comment(
    run_id: str,
    payload: CommentCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> CommentRead:
    await runs_service.get_run(session, user.id, run_id)
    comment = await comments_service.add_comment(session, user, run_id, payload.body)
    return CommentRead.model_validate(comment)
