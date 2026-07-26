"""Counts for the admin console, scoped to the calling user.

Platform-wide operations live in :mod:`app.api.routes.platform` behind superuser auth.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import __version__
from app.db import get_session
from app.models import Agent, AuditLog, NotificationChannel, Policy, Run, User
from app.security import get_current_user
from app.services import analytics as analytics_service

router = APIRouter()


@router.get("/stats", summary="System counts for the admin console")
async def admin_stats(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    async def count(model, **filters):
        q = select(func.count()).select_from(model).where(model.user_id == user.id)
        for k, v in filters.items():
            q = q.where(getattr(model, k) == v)
        return int(await session.scalar(q) or 0)

    violations = await session.scalar(
        select(func.count()).select_from(Run).where(
            Run.user_id == user.id, Run.policy_passed.is_(False)
        )
    )
    audit = await session.scalar(
        select(func.count()).select_from(AuditLog).where(AuditLog.user_id == user.id)
    )
    channels = await session.scalar(
        select(func.count()).select_from(NotificationChannel).where(
            NotificationChannel.user_id == user.id
        )
    )
    summary = await analytics_service.summary(session, user.id)
    return {
        "version": __version__,
        "user_email": user.email,
        "agents": await count(Agent),
        "policies": await count(Policy),
        "runs": await count(Run),
        "violations": int(violations or 0),
        "audit_entries": int(audit or 0),
        "notification_channels": int(channels or 0),
        "risk_score": summary["risk_score"],
        "total_cost_usd": summary["total_cost_usd"],
        "violations_today": summary["violations_today"],
    }
