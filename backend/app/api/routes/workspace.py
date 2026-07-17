from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import get_session
from app.models import User
from app.rbac import require_permission
from app.schemas.collab import InviteAccept, InviteCreate, InviteRead, MemberRead, RoleRead, WorkspaceRead, WorkspaceUpdate
from app.security import get_current_user
from app.services import audit as audit_service
from app.services import notifications as notify_service
from app.services import workspace as workspace_service

router = APIRouter()


@router.get("", response_model=WorkspaceRead, summary="Current workspace")
async def get_workspace(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    _ctx=Depends(require_permission("workspace:read")),
) -> WorkspaceRead:
    ws = await workspace_service.get_or_create_personal(session, user)
    return WorkspaceRead.model_validate(ws)


@router.patch("", response_model=WorkspaceRead, summary="Update workspace settings")
async def update_workspace(
    payload: WorkspaceUpdate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    _ctx=Depends(require_permission("workspace:write")),
) -> WorkspaceRead:
    ws = await workspace_service.get_or_create_personal(session, user)
    changes = payload.model_dump(exclude_unset=True)
    ws = await workspace_service.update_workspace(session, ws, changes)
    if "audit_retention_days" in changes:
        await audit_service.record(
            session,
            user,
            action="workspace.update_retention",
            resource_type="workspace",
            resource_id=ws.id,
            metadata={"audit_retention_days": changes["audit_retention_days"]},
        )
    if "policy_mode" in changes:
        await audit_service.record(
            session,
            user,
            action="workspace.update_policy_mode",
            resource_type="workspace",
            resource_id=ws.id,
            metadata={"policy_mode": changes["policy_mode"]},
        )
    return WorkspaceRead.model_validate(ws)


@router.get("/members", response_model=list[MemberRead], summary="Team members")
async def get_members(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    _ctx=Depends(require_permission("workspace:read")),
) -> list[MemberRead]:
    ws = await workspace_service.get_or_create_personal(session, user)
    members = await workspace_service.members(session, ws.id)
    return [MemberRead.model_validate(m) for m in members]


@router.get("/roles", response_model=list[RoleRead], summary="Available roles")
async def get_roles(user: User = Depends(get_current_user)) -> list[RoleRead]:
    return [RoleRead(**r) for r in workspace_service.roles()]


@router.get("/invites", response_model=list[InviteRead], summary="Pending workspace invites")
async def list_invites(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    _ctx=Depends(require_permission("workspace:read")),
) -> list[InviteRead]:
    ws = await workspace_service.get_or_create_personal(session, user)
    invites = await workspace_service.list_invites(session, ws.id)
    return [InviteRead.model_validate(i) for i in invites]


@router.post(
    "/invites",
    response_model=InviteRead,
    status_code=status.HTTP_201_CREATED,
    summary="Invite a teammate by email",
)
async def create_invite(
    payload: InviteCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    _ctx=Depends(require_permission("workspace:invite")),
) -> InviteRead:
    settings = get_settings()
    ws = await workspace_service.get_or_create_personal(session, user)
    invite = await workspace_service.create_invite(
        session, ws, email=payload.email, role=payload.role, invited_by=user.email
    )
    invite_url = f"{settings.frontend_url.rstrip('/')}/settings?invite={invite.token}"
    await notify_service.send_invite_email(
        to=invite.email,
        invite_url=invite_url,
        workspace_name=ws.name,
        role=invite.role,
    )
    await audit_service.record(
        session,
        user,
        action="workspace.invite",
        resource_type="workspace_invite",
        resource_id=invite.id,
        metadata={"email": invite.email, "role": invite.role},
    )
    return InviteRead.model_validate(invite)


@router.post(
    "/invites/accept",
    summary="Accept a workspace invite",
    status_code=status.HTTP_200_OK,
)
async def accept_invite(
    payload: InviteAccept,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    membership = await workspace_service.accept_invite(session, token=payload.token, user=user)
    await audit_service.record(
        session,
        user,
        action="workspace.invite_accept",
        resource_type="membership",
        resource_id=membership.id,
        metadata={"role": membership.role},
    )
    return {"status": "accepted", "role": membership.role, "workspace_id": membership.workspace_id}


@router.post(
    "/audit/purge",
    summary="Purge audit logs past retention window",
    dependencies=[Depends(require_permission("workspace:write"))],
)
async def purge_audit(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict[str, int]:
    ws = await workspace_service.get_or_create_personal(session, user)
    result = await audit_service.purge_expired(session, user.id, ws.audit_retention_days)
    await audit_service.record(
        session,
        user,
        action="audit.purge",
        resource_type="workspace",
        resource_id=ws.id,
        metadata=result,
    )
    return result
