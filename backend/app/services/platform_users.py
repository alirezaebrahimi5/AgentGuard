"""User provisioning.

Accounts arrive two ways: the owner creates them from the console, or someone verifies a
login code for an address nobody has claimed yet and open sign-up is on. Both go through
:func:`_provision_account`, so a self-served account is indistinguishable from one the
owner made — same personal workspace, same API key, same starting plan. Plans themselves
are never self-served outside billing.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Membership, Run, User, Workspace
from app.models.collab import ROLES
from app.security import generate_api_key, store_api_key_for_user
from app.services import auth_login
from app.services import workspace as workspace_service
from app.services.billing import plan_by_id

logger = logging.getLogger("agentguard.platform")


async def _describe(session: AsyncSession, user: User) -> dict[str, Any]:
    ws = await workspace_service.get_or_create_personal(session, user)
    role = await workspace_service.role_for(session, ws.id, user.id)
    runs = await session.scalar(select(func.count(Run.id)).where(Run.user_id == user.id))
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "is_active": user.is_active,
        "is_superuser": user.is_superuser,
        "created_at": user.created_at,
        "last_login_at": user.last_login_at,
        "workspace_id": ws.id,
        "workspace_name": ws.name,
        "plan": ws.plan,
        "role": role,
        "run_count": int(runs or 0),
    }


async def list_users(session: AsyncSession, *, query: str = "") -> list[dict[str, Any]]:
    stmt = select(User).order_by(User.created_at.desc())
    if query:
        stmt = stmt.where(User.email.ilike(f"%{query.strip().lower()}%"))
    result = await session.execute(stmt)
    return [await _describe(session, user) for user in result.scalars().all()]


async def _provision_account(
    session: AsyncSession,
    *,
    email: str,
    full_name: str = "",
    plan: str = "free",
    role: str = "admin",
    is_superuser: bool = False,
) -> tuple[User, str]:
    """Build a complete account: user, personal workspace, plan, membership, API key.

    Assumes the caller has already validated the inputs and confirmed the address is free.
    Returns the API key, which is the only moment it exists in readable form.
    """
    api_key = generate_api_key()
    user = User(email=email, api_key=api_key, full_name=full_name.strip())
    store_api_key_for_user(user, api_key)
    user.is_superuser = is_superuser
    session.add(user)
    await session.commit()
    await session.refresh(user)

    ws = await workspace_service.get_or_create_personal(session, user)
    if ws.plan != plan:
        await workspace_service.set_plan(session, ws, plan)
    if role != "admin":
        membership = (
            await session.execute(
                select(Membership).where(
                    Membership.workspace_id == ws.id, Membership.user_id == user.id
                )
            )
        ).scalar_one_or_none()
        if membership is not None:
            membership.role = role
            session.add(membership)
            await session.commit()
    return user, api_key


async def create_user(
    session: AsyncSession,
    *,
    email: str,
    full_name: str = "",
    plan: str = "free",
    role: str = "admin",
    is_superuser: bool = False,
) -> tuple[dict[str, Any], str]:
    """Create a user and return their description plus the API key, shown once."""
    email = auth_login.normalize_email(email)
    if plan_by_id(plan) is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Unknown plan '{plan}'.")
    if role not in ROLES:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, f"Invalid role. Choose one of: {', '.join(ROLES)}"
        )

    existing = (
        await session.execute(select(User).where(User.email == email))
    ).scalar_one_or_none()
    if existing is not None:
        detail = "A user with this email already exists."
        if not existing.is_active:
            # Deletion deactivates rather than erases, so the address stays taken.
            detail += " It is deactivated — re-enable it instead of creating a new one."
        raise HTTPException(status.HTTP_409_CONFLICT, detail)

    user, api_key = await _provision_account(
        session,
        email=email,
        full_name=full_name,
        plan=plan,
        role=role,
        is_superuser=is_superuser,
    )
    logger.info("Platform owner created user %s on plan %s.", email, plan)
    return await _describe(session, user), api_key


async def provision_signup(session: AsyncSession, *, email: str) -> User:
    """Create an account for someone who has just proved control of their mailbox.

    Only ever called from the verify step of the login flow, never from the request step —
    an account should exist because someone read a code we emailed them, not because
    someone typed an address into a form.
    """
    user, _ = await _provision_account(session, email=auth_login.normalize_email(email))
    logger.info("Self-signup created account %s.", user.email)
    return user


async def update_user(
    session: AsyncSession,
    *,
    actor: User,
    user_id: str,
    plan: str | None = None,
    role: str | None = None,
    is_active: bool | None = None,
    is_superuser: bool | None = None,
    full_name: str | None = None,
) -> dict[str, Any]:
    user = await session.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found.")

    # Losing your own superuser bit or disabling yourself locks the platform out of its
    # owner console with no in-app way back.
    if user.id == actor.id and (is_superuser is False or is_active is False):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "You cannot deactivate or demote your own owner account.",
        )

    if full_name is not None:
        user.full_name = full_name.strip()
    if is_superuser is not None:
        user.is_superuser = is_superuser
    if is_active is not None:
        user.is_active = is_active
    session.add(user)
    await session.commit()
    await session.refresh(user)

    if is_active is False:
        await auth_login.revoke_all_sessions(session, user.id)

    ws = await workspace_service.get_or_create_personal(session, user)
    if plan is not None and plan != ws.plan:
        await workspace_service.set_plan(session, ws, plan)
    if role is not None:
        if role not in ROLES:
            raise HTTPException(
                status.HTTP_400_BAD_REQUEST, f"Invalid role. Choose one of: {', '.join(ROLES)}"
            )
        membership = (
            await session.execute(
                select(Membership).where(
                    Membership.workspace_id == ws.id, Membership.user_id == user.id
                )
            )
        ).scalar_one_or_none()
        if membership is not None and membership.role != role:
            membership.role = role
            session.add(membership)
            await session.commit()

    return await _describe(session, user)


async def delete_user(session: AsyncSession, *, actor: User, user_id: str) -> None:
    user = await session.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found.")
    if user.id == actor.id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "You cannot delete your own account.")

    await auth_login.revoke_all_sessions(session, user.id)
    # Deactivate rather than hard-delete: runs, audit entries and policy versions all
    # reference the user, and an audit trail that loses its actor is worthless.
    user.is_active = False
    user.is_superuser = False
    session.add(user)
    await session.commit()
    logger.info("Platform owner deactivated user %s.", user.email)


async def rotate_user_key(session: AsyncSession, *, user_id: str) -> str:
    user = await session.get(User, user_id)
    if user is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found.")
    api_key = generate_api_key()
    store_api_key_for_user(user, api_key)
    session.add(user)
    await session.commit()
    return api_key


async def platform_stats(session: AsyncSession) -> dict[str, Any]:
    total_users = await session.scalar(select(func.count(User.id)))
    active_users = await session.scalar(
        select(func.count(User.id)).where(User.is_active.is_(True))
    )
    total_runs = await session.scalar(select(func.count(Run.id)))
    plans = await session.execute(
        select(Workspace.plan, func.count(Workspace.id)).group_by(Workspace.plan)
    )
    return {
        "total_users": int(total_users or 0),
        "active_users": int(active_users or 0),
        "total_runs": int(total_runs or 0),
        "workspaces_by_plan": {plan: int(count) for plan, count in plans.all()},
    }
