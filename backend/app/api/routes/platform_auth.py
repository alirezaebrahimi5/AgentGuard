"""Sign-in for the platform console.

Mounted under ``/platform/auth`` but deliberately outside the console's authentication
gate — you cannot require a session on the endpoint that issues one.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import get_session
from app.models import User
from app.schemas.admin_auth import (
    AdminConfigResponse,
    AdminLoginRequest,
    AdminLoginResponse,
    AdminPasswordChange,
    AdminUser,
)
from app.security import hash_token, require_platform_admin
from app.services import admin_auth
from app.services import audit as audit_service

router = APIRouter()


def _admin(user: User) -> AdminUser:
    return AdminUser(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_superuser=user.is_superuser,
        must_change_password=user.must_change_password,
        password_changed_at=user.password_changed_at,
        last_login_at=user.last_login_at,
    )


def _bearer(authorization: str | None) -> str:
    if authorization and authorization.lower().startswith("bearer "):
        return authorization[7:].strip()
    return ""


@router.get("/config", response_model=AdminConfigResponse, summary="Console login config")
async def config(session: AsyncSession = Depends(get_session)) -> AdminConfigResponse:
    settings = get_settings()
    admin = (
        await session.execute(
            select(User).where(User.email == settings.platform_admin_email)
        )
    ).scalar_one_or_none()
    return AdminConfigResponse(
        password_min_length=settings.admin_password_min_length,
        default_password_active=bool(
            admin is not None and admin.must_change_password and not settings.is_production
        ),
        environment=settings.environment,
    )


@router.post("/login", response_model=AdminLoginResponse, summary="Sign in to the console")
async def login(
    payload: AdminLoginRequest,
    request: Request,
    user_agent: str | None = Header(default=None, alias="User-Agent"),
    session: AsyncSession = Depends(get_session),
) -> AdminLoginResponse:
    admin, token, expires_at = await admin_auth.login(
        session,
        email=str(payload.email),
        password=payload.password,
        user_agent=user_agent or "",
    )
    await audit_service.record(
        session,
        admin,
        action="platform.login",
        resource_type="platform",
        resource_id=admin.id,
        metadata={"ip": request.client.host if request.client else ""},
    )
    return AdminLoginResponse(token=token, expires_at=expires_at, admin=_admin(admin))


@router.get("/me", response_model=AdminUser, summary="Current console admin")
async def me(admin: User = Depends(require_platform_admin)) -> AdminUser:
    return _admin(admin)


@router.post("/logout", summary="End the console session")
async def logout(
    authorization: str | None = Header(default=None),
    admin: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_session),
) -> dict[str, bool]:
    token = _bearer(authorization)
    return {"revoked": await admin_auth.logout(session, token) if token else False}


@router.post("/change-password", response_model=AdminUser, summary="Change your password")
async def change_password(
    payload: AdminPasswordChange,
    authorization: str | None = Header(default=None),
    admin: User = Depends(require_platform_admin),
    session: AsyncSession = Depends(get_session),
) -> AdminUser:
    token = _bearer(authorization)
    await admin_auth.change_password(
        session,
        user=admin,
        current_password=payload.current_password,
        new_password=payload.new_password,
        # Keep the caller signed in; every other console session is dropped.
        keep_token_hash=hash_token(token) if token else None,
    )
    await audit_service.record(
        session,
        admin,
        action="platform.password_changed",
        resource_type="platform",
        resource_id=admin.id,
    )
    await session.refresh(admin)
    return _admin(admin)
