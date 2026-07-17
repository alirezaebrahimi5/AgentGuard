from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import User
from app.rbac import require_permission
from app.security import get_current_user, rotate_api_key
from app.services import audit as audit_service

router = APIRouter()


@router.get("/me", summary="Return the authenticated user")
async def me(user: User = Depends(get_current_user)) -> dict[str, object]:
    return {
        "id": user.id,
        "email": user.email,
        "is_active": user.is_active,
        "created_at": user.created_at,
        "api_key_hashed": user.api_key_hash is not None,
    }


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
