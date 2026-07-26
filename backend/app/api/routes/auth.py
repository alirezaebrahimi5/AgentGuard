from __future__ import annotations

from fastapi import APIRouter, BackgroundTasks, Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import User
from app.rbac import require_permission
from app.schemas.auth import (
    AuthConfigResponse,
    LoginRequest,
    LoginRequestResponse,
    LoginVerifyRequest,
    LoginVerifyResponse,
    SessionUser,
)
from app.security import SESSION_TOKEN_PREFIX, get_current_user, rotate_api_key
from app.services import audit as audit_service
from app.services import auth_login, platform as platform_service

router = APIRouter()


async def _session_user(session: AsyncSession, user: User) -> SessionUser:
    """Fold the user's workspace and role into one payload the dashboard can render."""
    from app.services import workspace as workspace_service

    ws = await workspace_service.get_or_create_personal(session, user)
    role = await workspace_service.role_for(session, ws.id, user.id)
    return SessionUser(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        is_active=user.is_active,
        is_superuser=user.is_superuser,
        plan=ws.plan,
        workspace_id=ws.id,
        workspace_name=ws.name,
        role=role,
        last_login_at=user.last_login_at,
    )


@router.get(
    "/config",
    response_model=AuthConfigResponse,
    summary="Public login configuration (no auth)",
)
async def auth_config(session: AsyncSession = Depends(get_session)) -> AuthConfigResponse:
    return AuthConfigResponse(**await platform_service.public_auth_config(session))


@router.post(
    "/login/request",
    response_model=LoginRequestResponse,
    summary="Email a one-time sign-in code",
)
async def login_request(
    payload: LoginRequest,
    request: Request,
    background: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
) -> LoginRequestResponse:
    result = await auth_login.request_login_code(
        session,
        email=str(payload.email),
        request_ip=request.client.host if request.client else "",
        background=background,
    )
    return LoginRequestResponse(**result)


@router.post(
    "/login/verify",
    response_model=LoginVerifyResponse,
    summary="Exchange a code for a session token",
)
async def login_verify(
    payload: LoginVerifyRequest,
    user_agent: str | None = Header(default=None, alias="User-Agent"),
    session: AsyncSession = Depends(get_session),
) -> LoginVerifyResponse:
    user, token, expires_at, created = await auth_login.verify_login_code(
        session,
        email=str(payload.email),
        code=payload.code,
        user_agent=user_agent or "",
    )
    await audit_service.record(
        session,
        user,
        action="auth.signup" if created else "auth.login",
        resource_type="user",
        resource_id=user.id,
    )
    return LoginVerifyResponse(
        token=token,
        expires_at=expires_at,
        created=created,
        user=await _session_user(session, user),
    )


@router.post("/logout", summary="Revoke the current session token")
async def logout(
    authorization: str | None = Header(default=None),
    session: AsyncSession = Depends(get_session),
) -> dict[str, bool]:
    token = ""
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    if not token.startswith(SESSION_TOKEN_PREFIX):
        # API keys are not sessions; nothing to revoke, and rotating one is a separate,
        # much more destructive action.
        return {"revoked": False}
    return {"revoked": await auth_login.revoke_session(session, token)}


@router.get("/me", response_model=SessionUser, summary="Return the authenticated user")
async def me(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> SessionUser:
    return await _session_user(session, user)


@router.post(
    "/rotate-key",
    summary="Rotate API key (returns new key once)",
    dependencies=[Depends(require_permission("workspace:write"))],
)
async def rotate_key(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    new_key = await rotate_api_key(session, user)
    await audit_service.record(
        session,
        user,
        action="auth.rotate_key",
        resource_type="user",
        resource_id=user.id,
    )
    return {"api_key": new_key, "message": "Store this key securely — it won't be shown again."}
