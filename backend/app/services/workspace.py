from __future__ import annotations

import secrets
from datetime import timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Membership, User, Workspace
from app.models.base import utcnow
from app.models.collab import ROLES, WorkspaceInvite


async def get_or_create_personal(session: AsyncSession, user: User) -> Workspace:
    """Every user gets a personal workspace where they are admin.

    Full multi-tenant invitations/RBAC enforcement is a tracked follow-up; this
    provides the workspace + membership + roles surface the UI needs today.
    """
    result = await session.execute(
        select(Workspace).where(Workspace.owner_user_id == user.id)
    )
    workspace = result.scalars().first()
    if workspace is None:
        workspace = Workspace(owner_user_id=user.id, name=f"{user.email.split('@')[0]}'s workspace")
        session.add(workspace)
        await session.flush()
        session.add(Membership(workspace_id=workspace.id, user_id=user.id, role="admin"))
        await session.commit()
        await session.refresh(workspace)
    return workspace


async def members(session: AsyncSession, workspace_id: str) -> list[Membership]:
    result = await session.execute(
        select(Membership).where(Membership.workspace_id == workspace_id)
    )
    return list(result.scalars().all())


async def update_workspace(session: AsyncSession, workspace: Workspace, changes: dict) -> Workspace:
    for key, value in changes.items():
        setattr(workspace, key, value)
    session.add(workspace)
    await session.commit()
    await session.refresh(workspace)
    return workspace


def roles() -> list[dict[str, str]]:
    descriptions = {
        "admin": "Full access: manage team, billing, policies, and settings.",
        "developer": "Create/edit agents & policies, run replays.",
        "auditor": "Read-only across runs & audit logs; can export.",
        "viewer": "Read-only dashboards and runs.",
    }
    return [{"role": r, "description": descriptions[r]} for r in ROLES]


async def list_invites(session: AsyncSession, workspace_id: str) -> list[WorkspaceInvite]:
    result = await session.execute(
        select(WorkspaceInvite)
        .where(WorkspaceInvite.workspace_id == workspace_id)
        .order_by(WorkspaceInvite.created_at.desc())
    )
    return list(result.scalars().all())


async def create_invite(
    session: AsyncSession,
    workspace: Workspace,
    *,
    email: str,
    role: str,
    invited_by: str,
) -> WorkspaceInvite:
    if role not in ROLES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Invalid role. Choose one of: {', '.join(ROLES)}")
    email = email.strip().lower()
    existing = await session.execute(
        select(WorkspaceInvite).where(
            WorkspaceInvite.workspace_id == workspace.id,
            WorkspaceInvite.email == email,
            WorkspaceInvite.status == "pending",
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status.HTTP_409_CONFLICT, "An invite is already pending for this email.")

    invite = WorkspaceInvite(
        workspace_id=workspace.id,
        email=email,
        role=role,
        token=secrets.token_urlsafe(24),
        invited_by=invited_by,
    )
    session.add(invite)
    await session.commit()
    await session.refresh(invite)
    return invite


async def accept_invite(
    session: AsyncSession,
    *,
    token: str,
    user: User,
) -> Membership:
    result = await session.execute(
        select(WorkspaceInvite).where(
            WorkspaceInvite.token == token,
            WorkspaceInvite.status == "pending",
        )
    )
    invite = result.scalar_one_or_none()
    if invite is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Invite not found or already used.")
    now = utcnow()
    expires = invite.expires_at
    if expires.tzinfo is None and now.tzinfo is not None:
        expires = expires.replace(tzinfo=timezone.utc)
    elif expires.tzinfo is not None and now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    if expires < now:
        invite.status = "revoked"
        session.add(invite)
        await session.commit()
        raise HTTPException(status.HTTP_410_GONE, "Invite has expired.")

    if user.email.lower() != invite.email.lower():
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "This invite was sent to a different email address.",
        )

    existing = await session.execute(
        select(Membership).where(
            Membership.workspace_id == invite.workspace_id,
            Membership.user_id == user.id,
        )
    )
    if existing.scalar_one_or_none():
        invite.status = "accepted"
        session.add(invite)
        await session.commit()
        raise HTTPException(status.HTTP_409_CONFLICT, "You are already a member of this workspace.")

    membership = Membership(
        workspace_id=invite.workspace_id,
        user_id=user.id,
        role=invite.role,
    )
    invite.status = "accepted"
    session.add(membership)
    session.add(invite)
    await session.commit()
    await session.refresh(membership)
    return membership


async def upgrade_workspace_plan(
    session: AsyncSession,
    *,
    customer_email: str,
    plan_id: str,
) -> Workspace | None:
    from app.models import User as UserModel

    result = await session.execute(select(UserModel).where(UserModel.email == customer_email))
    user = result.scalar_one_or_none()
    if user is None:
        return None
    ws = await get_or_create_personal(session, user)
    ws.plan = plan_id
    session.add(ws)
    await session.commit()
    await session.refresh(ws)
    return ws
