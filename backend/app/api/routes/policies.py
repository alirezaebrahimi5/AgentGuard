from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import User
from app.schemas.common import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, Message, Page, build_page
from app.schemas.ops import CreateFromTemplate, PolicyTemplate, PolicyVersionRead
from app.schemas.policy import (
    PolicyCreate,
    PolicyRead,
    PolicyTestRequest,
    PolicyTestResponse,
    PolicyUpdate,
    VerdictRead,
)
from app.rbac import require_permission
from app.security import get_current_user
from app.services import audit as audit_service
from app.services import policies as policies_service
from app.services import policy_templates
from app.services.policy_ai import evaluate_all
from app.services.policy_engine import RunData

router = APIRouter()


@router.get("", response_model=Page[PolicyRead], summary="List policies", dependencies=[Depends(require_permission("policies:read"))])
async def list_policies(
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> Page[PolicyRead]:
    policies, total = await policies_service.list_policies(
        session, user.id, limit=limit, offset=offset
    )
    return build_page(
        [PolicyRead.model_validate(p) for p in policies],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=PolicyRead, status_code=status.HTTP_201_CREATED, summary="Create policy", dependencies=[Depends(require_permission("policies:write"))])
async def create_policy(
    payload: PolicyCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> PolicyRead:
    policy = await policies_service.create_policy(
        session, user.id, payload.model_dump(), changed_by=user.email
    )
    await audit_service.record(
        session, user, action="policy.create", resource_type="policy",
        resource_id=policy.id, metadata={"type": policy.type, "name": policy.name},
    )
    return PolicyRead.model_validate(policy)


# ---- literal paths (declared before /{policy_id}) ----


@router.get("/templates", response_model=list[PolicyTemplate], summary="Policy template gallery")
async def list_templates(user: User = Depends(get_current_user)) -> list[PolicyTemplate]:
    return [PolicyTemplate(**t) for t in policy_templates.TEMPLATES]


@router.post("/from-template", response_model=PolicyRead, status_code=status.HTTP_201_CREATED,
             summary="Create a policy from a template")
async def create_from_template(
    payload: CreateFromTemplate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> PolicyRead:
    template = policy_templates.by_id(payload.template_id)
    if template is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Template not found.")
    data = {
        "name": payload.name or template["name"],
        "type": template["type"],
        "severity": template["severity"],
        "config": template["config"],
        "agent_id": payload.agent_id,
        "enabled": True,
    }
    policy = await policies_service.create_policy(session, user.id, data, changed_by=user.email)
    await audit_service.record(
        session, user, action="policy.create_from_template", resource_type="policy",
        resource_id=policy.id, metadata={"template_id": payload.template_id},
    )
    return PolicyRead.model_validate(policy)


@router.post("/test", response_model=PolicyTestResponse, summary="Test policies against a sample run")
async def test_policies(
    payload: PolicyTestRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> PolicyTestResponse:
    all_policies = await policies_service.all_policies(session, user.id)
    if payload.policy_ids is not None:
        wanted = set(payload.policy_ids)
        all_policies = [p for p in all_policies if p.id in wanted]

    data = RunData(
        input=payload.input,
        output=payload.output,
        tools_used=payload.tools_used,
        metadata=payload.metadata,
    )
    verdicts = await evaluate_all(data, [policies_service.to_spec(p) for p in all_policies])
    violations = [v for v in verdicts if not v.passed]
    return PolicyTestResponse(
        passed=not violations,
        violation_count=len(violations),
        verdicts=[VerdictRead(**v.__dict__) for v in verdicts],
    )


# ---- parametrized paths ----


@router.get("/{policy_id}", response_model=PolicyRead, summary="Get policy")
async def get_policy(
    policy_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> PolicyRead:
    policy = await policies_service.get_policy(session, user.id, policy_id)
    return PolicyRead.model_validate(policy)


@router.get("/{policy_id}/versions", response_model=list[PolicyVersionRead],
            summary="Policy version history")
async def policy_versions(
    policy_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[PolicyVersionRead]:
    await policies_service.get_policy(session, user.id, policy_id)  # ownership check
    versions = await policies_service.list_versions(session, policy_id)
    return [PolicyVersionRead.model_validate(v) for v in versions]


@router.patch("/{policy_id}", response_model=PolicyRead, summary="Update policy")
async def update_policy(
    policy_id: str,
    payload: PolicyUpdate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> PolicyRead:
    policy = await policies_service.get_policy(session, user.id, policy_id)
    changes = payload.model_dump(exclude_unset=True)
    policy = await policies_service.update_policy(session, policy, changes, changed_by=user.email)
    await audit_service.record(
        session, user, action="policy.update", resource_type="policy",
        resource_id=policy.id, metadata={"changes": list(changes.keys())},
    )
    return PolicyRead.model_validate(policy)


@router.delete("/{policy_id}", response_model=Message, summary="Delete policy")
async def delete_policy(
    policy_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> Message:
    policy = await policies_service.get_policy(session, user.id, policy_id)
    await policies_service.delete_policy(session, policy)
    await audit_service.record(
        session, user, action="policy.delete", resource_type="policy", resource_id=policy_id,
    )
    return Message(detail="Policy deleted.")
