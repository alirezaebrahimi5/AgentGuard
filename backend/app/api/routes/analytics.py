from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import User
from app.security import get_current_user
from app.services import analytics as analytics_service

router = APIRouter()


@router.get("/summary", summary="Headline metrics for the dashboard")
async def summary(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> dict[str, Any]:
    return await analytics_service.summary(session, user.id)


@router.get("/timeseries", summary="Runs / violations / cost per day")
async def timeseries(
    days: int = Query(default=14, ge=1, le=90),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[dict[str, Any]]:
    return await analytics_service.timeseries(session, user.id, days)


@router.get("/violations-by-type", summary="Violation counts grouped by policy type")
async def violations_by_type(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[dict[str, Any]]:
    return await analytics_service.violations_by_type(session, user.id)


@router.get("/agent-risk", summary="Per-agent risk heatmap data")
async def agent_risk(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> list[dict[str, Any]]:
    return await analytics_service.agent_risk(session, user.id)
