"""Role-based access control for workspace members."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from fastapi import Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import Membership, User, Workspace
from app.security import get_current_user

# permission -> roles allowed
PERMISSIONS: dict[str, frozenset[str]] = {
    "runs:read": frozenset({"admin", "developer", "auditor", "viewer"}),
    "runs:write": frozenset({"admin", "developer"}),
    "policies:read": frozenset({"admin", "developer", "auditor", "viewer"}),
    "policies:write": frozenset({"admin", "developer"}),
    "agents:read": frozenset({"admin", "developer", "auditor", "viewer"}),
    "agents:write": frozenset({"admin", "developer"}),
    "audit:read": frozenset({"admin", "auditor", "developer", "viewer"}),
    "audit:export": frozenset({"admin", "auditor"}),
    "workspace:read": frozenset({"admin", "developer", "auditor", "viewer"}),
    "workspace:write": frozenset({"admin"}),
    "workspace:invite": frozenset({"admin"}),
    "billing:read": frozenset({"admin", "developer", "auditor"}),
    "billing:write": frozenset({"admin"}),
    "notifications:write": frozenset({"admin", "developer"}),
    "admin:ops": frozenset({"admin"}),
}


async def get_workspace_context(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> tuple[User, Workspace, Membership]:
    """Resolve the user's personal workspace and membership role."""
    from app.services import workspace as workspace_service

    ws = await workspace_service.get_or_create_personal(session, user)
    result = await session.execute(
        select(Membership).where(
            Membership.workspace_id == ws.id,
            Membership.user_id == user.id,
        )
    )
    membership = result.scalar_one_or_none()
    if membership is None:
        membership = Membership(workspace_id=ws.id, user_id=user.id, role="admin")
        session.add(membership)
        await session.commit()
        await session.refresh(membership)
    return user, ws, membership


def require_permission(permission: str) -> Callable[..., Any]:
    allowed = PERMISSIONS.get(permission)
    if allowed is None:
        raise ValueError(f"Unknown permission: {permission}")

    async def _dep(
        ctx: tuple[User, Workspace, Membership] = Depends(get_workspace_context),
    ) -> tuple[User, Workspace, Membership]:
        _, ws, membership = ctx
        if membership.role not in allowed:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                f"Role '{membership.role}' cannot perform '{permission}'.",
            )
        return ctx

    return _dep
