from __future__ import annotations

from collections import defaultdict
from datetime import timedelta
from typing import Any

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Agent, PolicyEvaluation, Run
from app.models.base import utcnow


async def summary(session: AsyncSession, user_id: str) -> dict[str, Any]:
    total_runs = await session.scalar(
        select(func.count()).select_from(Run).where(Run.user_id == user_id)
    ) or 0
    violations = await session.scalar(
        select(func.count()).select_from(Run).where(Run.user_id == user_id, Run.policy_passed.is_(False))
    ) or 0
    active_agents = await session.scalar(
        select(func.count()).select_from(Agent).where(Agent.user_id == user_id)
    ) or 0
    total_cost = await session.scalar(
        select(func.coalesce(func.sum(Run.estimated_cost_usd), 0.0)).where(Run.user_id == user_id)
    ) or 0.0

    day_ago = utcnow() - timedelta(days=1)
    violations_today = await session.scalar(
        select(func.count()).select_from(Run).where(
            Run.user_id == user_id, Run.policy_passed.is_(False), Run.created_at >= day_ago
        )
    ) or 0

    risk_score = int(round(100 * violations / total_runs)) if total_runs else 0
    return {
        "total_runs": int(total_runs),
        "active_agents": int(active_agents),
        "violations": int(violations),
        "violations_today": int(violations_today),
        "risk_score": risk_score,
        "total_cost_usd": round(float(total_cost), 4),
    }


async def timeseries(session: AsyncSession, user_id: str, days: int = 14) -> list[dict[str, Any]]:
    since = utcnow() - timedelta(days=days)
    result = await session.execute(
        select(Run.created_at, Run.policy_passed, Run.estimated_cost_usd).where(
            Run.user_id == user_id, Run.created_at >= since
        )
    )
    buckets: dict[str, dict[str, float]] = defaultdict(lambda: {"runs": 0, "violations": 0, "cost_usd": 0.0})
    for created_at, passed, cost in result.all():
        day = created_at.date().isoformat()
        buckets[day]["runs"] += 1
        if not passed:
            buckets[day]["violations"] += 1
        buckets[day]["cost_usd"] += float(cost or 0)

    # Fill missing days for a continuous chart.
    out: list[dict[str, Any]] = []
    for i in range(days, -1, -1):
        day = (utcnow() - timedelta(days=i)).date().isoformat()
        b = buckets.get(day, {"runs": 0, "violations": 0, "cost_usd": 0.0})
        out.append({
            "date": day,
            "runs": int(b["runs"]),
            "violations": int(b["violations"]),
            "cost_usd": round(b["cost_usd"], 4),
        })
    return out


async def violations_by_type(session: AsyncSession, user_id: str) -> list[dict[str, Any]]:
    # Join evaluations to runs to scope by user.
    result = await session.execute(
        select(PolicyEvaluation.policy_type, func.count())
        .select_from(PolicyEvaluation)
        .join(Run, Run.id == PolicyEvaluation.run_id)
        .where(Run.user_id == user_id, PolicyEvaluation.passed.is_(False))
        .group_by(PolicyEvaluation.policy_type)
    )
    return [{"type": t, "count": int(c)} for t, c in result.all()]


async def agent_risk(session: AsyncSession, user_id: str) -> list[dict[str, Any]]:
    result = await session.execute(
        select(
            Agent.id,
            Agent.name,
            func.count(Run.id),
            func.coalesce(func.sum(case((Run.policy_passed.is_(False), 1), else_=0)), 0),
            func.coalesce(func.sum(Run.estimated_cost_usd), 0.0),
        )
        .select_from(Agent)
        .join(Run, Run.agent_id == Agent.id, isouter=True)
        .where(Agent.user_id == user_id)
        .group_by(Agent.id, Agent.name)
    )
    rows: list[dict[str, Any]] = []
    for agent_id, name, runs, violations, cost in result.all():
        runs = int(runs or 0)
        violations = int(violations or 0)
        risk = int(round(100 * violations / runs)) if runs else 0
        rows.append({
            "agent_id": agent_id,
            "name": name,
            "runs": runs,
            "violations": violations,
            "risk_score": risk,
            "cost_usd": round(float(cost or 0), 4),
        })
    rows.sort(key=lambda r: r["risk_score"], reverse=True)
    return rows
