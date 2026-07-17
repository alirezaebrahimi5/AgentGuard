"""Internal admin endpoints (seed data, system stats).

These are for local/dev ops — not a public admin API. Same API-key auth as
everything else; in production, restrict by network or a dedicated admin key.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app import __version__
from app.db import get_session
from app.models import Agent, AuditLog, NotificationChannel, Policy, Run, User
from app.security import get_current_user
from app.services import analytics as analytics_service
from app.services.mock_data import clear_mock_data, seed_mock_data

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


@router.post("/seed", summary="Generate mock demo data")
async def admin_seed(
    force: bool = Query(default=False, description="Wipe mock runs and re-seed"),
    runs: int = Query(default=200, ge=10, le=500),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    return await seed_mock_data(session, user, force=force, run_count=runs)


@router.delete("/seed", summary="Remove mock-tagged runs only")
async def admin_clear_mock(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict[str, str]:
    await clear_mock_data(session, user.id)
    return {"detail": "Mock runs cleared."}
