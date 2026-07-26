"""Platform owner console.

Sits above workspaces: every endpoint here requires a platform-console credential, not a
workspace role and not a customer dashboard session. This is where the startup owner
watches the whole deployment, provisions customers, and assigns plans.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import User
from app.schemas.platform import (
    PlatformAnalytics,
    PlatformOverview,
    PlatformSettingsResponse,
    PlatformSettingsUpdate,
    PlatformStats,
    PlatformUser,
    PlatformUserCreate,
    PlatformUserCreated,
    PlatformUserPassword,
    PlatformUserUpdate,
)
from app.security import require_platform_admin
from app.services import admin_auth
from app.services import audit as audit_service
from app.services import platform as platform_service
from app.services import platform_analytics
from app.services import platform_users
from app.services.billing import PLANS

router = APIRouter(dependencies=[Depends(require_platform_admin)])


@router.get("/analytics", response_model=PlatformAnalytics, summary="Whole-platform analytics")
async def analytics(
    days: int = Query(default=30, ge=1, le=365),
    session: AsyncSession = Depends(get_session),
) -> PlatformAnalytics:
    return PlatformAnalytics(**await platform_analytics.full_report(session, days=days))


@router.get("/overview", response_model=PlatformOverview, summary="Owner console overview")
async def overview(session: AsyncSession = Depends(get_session)) -> PlatformOverview:
    return PlatformOverview(
        settings=PlatformSettingsResponse(**await platform_service.snapshot(session)),
        stats=PlatformStats(**await platform_users.platform_stats(session)),
        plans=PLANS,
    )


@router.get("/settings", response_model=PlatformSettingsResponse, summary="Runtime settings")
async def get_settings_(
    session: AsyncSession = Depends(get_session),
) -> PlatformSettingsResponse:
    return PlatformSettingsResponse(**await platform_service.snapshot(session))


@router.patch("/settings", response_model=PlatformSettingsResponse, summary="Runtime switches")
async def update_settings(
    payload: PlatformSettingsUpdate,
    session: AsyncSession = Depends(get_session),
    actor: User = Depends(require_platform_admin),
) -> PlatformSettingsResponse:
    if payload.dev_mode is not None:
        await platform_service.set_dev_mode(session, payload.dev_mode, actor=actor.email)
        await audit_service.record(
            session,
            actor,
            action="platform.dev_mode",
            resource_type="platform",
            resource_id="settings",
            metadata={"dev_mode": payload.dev_mode},
        )
    if payload.allow_signup is not None:
        await platform_service.set_signup_allowed(
            session, payload.allow_signup, actor=actor.email
        )
        await audit_service.record(
            session,
            actor,
            action="platform.allow_signup",
            resource_type="platform",
            resource_id="settings",
            metadata={"allow_signup": payload.allow_signup},
        )
    return PlatformSettingsResponse(**await platform_service.snapshot(session))


@router.get("/users", response_model=list[PlatformUser], summary="List every user")
async def list_users(
    q: str = Query(default="", description="Filter by email substring"),
    session: AsyncSession = Depends(get_session),
) -> list[PlatformUser]:
    rows = await platform_users.list_users(session, query=q)
    return [PlatformUser(**row) for row in rows]


@router.post(
    "/users",
    response_model=PlatformUserCreated,
    status_code=status.HTTP_201_CREATED,
    summary="Create a user and assign a plan",
)
async def create_user(
    payload: PlatformUserCreate,
    session: AsyncSession = Depends(get_session),
    actor: User = Depends(require_platform_admin),
) -> PlatformUserCreated:
    row, api_key = await platform_users.create_user(
        session,
        email=str(payload.email),
        full_name=payload.full_name,
        plan=payload.plan,
        role=payload.role,
        is_superuser=payload.is_superuser,
    )
    await audit_service.record(
        session,
        actor,
        action="platform.user_create",
        resource_type="user",
        resource_id=row["id"],
        metadata={"email": row["email"], "plan": row["plan"]},
    )
    return PlatformUserCreated(user=PlatformUser(**row), api_key=api_key)


@router.patch("/users/{user_id}", response_model=PlatformUser, summary="Update a user or plan")
async def update_user(
    user_id: str,
    payload: PlatformUserUpdate,
    session: AsyncSession = Depends(get_session),
    actor: User = Depends(require_platform_admin),
) -> PlatformUser:
    row = await platform_users.update_user(
        session,
        actor=actor,
        user_id=user_id,
        plan=payload.plan,
        role=payload.role,
        is_active=payload.is_active,
        is_superuser=payload.is_superuser,
        full_name=payload.full_name,
    )
    await audit_service.record(
        session,
        actor,
        action="platform.user_update",
        resource_type="user",
        resource_id=user_id,
        metadata=payload.model_dump(exclude_none=True),
    )
    return PlatformUser(**row)


@router.post(
    "/users/{user_id}/rotate-key",
    summary="Issue a new API key for a user",
)
async def rotate_key(
    user_id: str,
    session: AsyncSession = Depends(get_session),
    actor: User = Depends(require_platform_admin),
) -> dict[str, str]:
    api_key = await platform_users.rotate_user_key(session, user_id=user_id)
    await audit_service.record(
        session,
        actor,
        action="platform.user_rotate_key",
        resource_type="user",
        resource_id=user_id,
    )
    return {"api_key": api_key, "message": "Shown once — hand it over securely."}


@router.delete(
    "/users/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Deactivate a user and revoke their sessions",
)
async def delete_user(
    user_id: str,
    session: AsyncSession = Depends(get_session),
    actor: User = Depends(require_platform_admin),
) -> Response:
    await platform_users.delete_user(session, actor=actor, user_id=user_id)
    await audit_service.record(
        session,
        actor,
        action="platform.user_delete",
        resource_type="user",
        resource_id=user_id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/users/{user_id}/password",
    summary="Set another admin's console password",
)
async def set_admin_password(
    user_id: str,
    payload: PlatformUserPassword,
    session: AsyncSession = Depends(get_session),
    actor: User = Depends(require_platform_admin),
) -> dict[str, str]:
    """Give a fellow admin a console password, or reset one they have lost.

    Only superusers get a password at all — a customer signing in with one would be a
    weaker credential than the email code they already have.
    """
    target = await session.get(User, user_id)
    if target is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found.")
    if not target.is_superuser:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Only platform admins sign in with a password. Make them an admin first.",
        )
    await admin_auth.set_password(session, user=target, new_password=payload.password)
    await audit_service.record(
        session,
        actor,
        action="platform.admin_password_set",
        resource_type="user",
        resource_id=user_id,
        metadata={"email": target.email},
    )
    return {
        "message": f"Password set for {target.email}. They must change it at next sign-in."
    }
