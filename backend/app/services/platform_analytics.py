"""Whole-deployment analytics for the console.

The customer-facing analytics service answers "how is my workspace doing". These answer
"how is the business doing", so nothing here is scoped to a user: totals across every
workspace, growth over time, who the heaviest tenants are, and what the plan mix implies
for revenue.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import timedelta
from typing import Any

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Agent, Membership, PolicyEvaluation, Run, User, Workspace
from app.models.base import utcnow
from app.services.billing import PLANS, plan_by_id


async def _count(session: AsyncSession, stmt) -> int:
    return int(await session.scalar(stmt) or 0)


async def overview(session: AsyncSession) -> dict[str, Any]:
    """Headline numbers for the top of the console."""
    now = utcnow()
    day_ago = now - timedelta(days=1)
    week_ago = now - timedelta(days=7)

    total_users = await _count(session, select(func.count(User.id)))
    active_users = await _count(
        session, select(func.count(User.id)).where(User.is_active.is_(True))
    )
    new_users_7d = await _count(
        session, select(func.count(User.id)).where(User.created_at >= week_ago)
    )
    signed_in_7d = await _count(
        session, select(func.count(User.id)).where(User.last_login_at >= week_ago)
    )

    total_runs = await _count(session, select(func.count(Run.id)))
    runs_24h = await _count(
        session, select(func.count(Run.id)).where(Run.created_at >= day_ago)
    )
    violations = await _count(
        session, select(func.count(Run.id)).where(Run.policy_passed.is_(False))
    )
    violations_24h = await _count(
        session,
        select(func.count(Run.id)).where(
            Run.policy_passed.is_(False), Run.created_at >= day_ago
        ),
    )
    total_cost = float(
        await session.scalar(select(func.coalesce(func.sum(Run.estimated_cost_usd), 0.0))) or 0.0
    )

    return {
        "total_users": total_users,
        "active_users": active_users,
        "new_users_7d": new_users_7d,
        "signed_in_7d": signed_in_7d,
        "total_workspaces": await _count(session, select(func.count(Workspace.id))),
        "total_agents": await _count(session, select(func.count(Agent.id))),
        "total_runs": total_runs,
        "runs_24h": runs_24h,
        "violations": violations,
        "violations_24h": violations_24h,
        "violation_rate": round(100 * violations / total_runs, 1) if total_runs else 0.0,
        "total_cost_usd": round(total_cost, 4),
    }


async def growth(session: AsyncSession, days: int = 30) -> list[dict[str, Any]]:
    """Signups and traffic per day, zero-filled so the chart has no gaps."""
    since = utcnow() - timedelta(days=days)

    buckets: dict[str, dict[str, float]] = defaultdict(
        lambda: {"signups": 0, "runs": 0, "violations": 0, "cost_usd": 0.0}
    )

    users = await session.execute(select(User.created_at).where(User.created_at >= since))
    for (created_at,) in users.all():
        buckets[created_at.date().isoformat()]["signups"] += 1

    runs = await session.execute(
        select(Run.created_at, Run.policy_passed, Run.estimated_cost_usd).where(
            Run.created_at >= since
        )
    )
    for created_at, passed, cost in runs.all():
        day = buckets[created_at.date().isoformat()]
        day["runs"] += 1
        if not passed:
            day["violations"] += 1
        day["cost_usd"] += float(cost or 0)

    out: list[dict[str, Any]] = []
    for offset in range(days, -1, -1):
        key = (utcnow() - timedelta(days=offset)).date().isoformat()
        b = buckets.get(key, {"signups": 0, "runs": 0, "violations": 0, "cost_usd": 0.0})
        out.append(
            {
                "date": key,
                "signups": int(b["signups"]),
                "runs": int(b["runs"]),
                "violations": int(b["violations"]),
                "cost_usd": round(b["cost_usd"], 4),
            }
        )
    return out


async def plan_breakdown(session: AsyncSession) -> list[dict[str, Any]]:
    """Workspaces per plan, with the monthly revenue that implies.

    Enterprise is priced per contract, so it contributes to the count but not to the
    figure — a made-up number there would be worse than an honest gap.
    """
    rows = await session.execute(
        select(Workspace.plan, func.count(Workspace.id)).group_by(Workspace.plan)
    )
    counts = {plan: int(n) for plan, n in rows.all()}

    out: list[dict[str, Any]] = []
    for plan in PLANS:
        count = counts.pop(plan["id"], 0)
        price = plan.get("price_usd")
        out.append(
            {
                "plan": plan["id"],
                "name": plan["name"],
                "price_usd": price,
                "workspaces": count,
                "mrr_usd": round(price * count, 2) if isinstance(price, (int, float)) else None,
            }
        )
    # Anything stored that is no longer a known plan still needs showing, not hiding.
    for plan_id, count in counts.items():
        out.append(
            {
                "plan": plan_id,
                "name": plan_id.title(),
                "price_usd": None,
                "workspaces": count,
                "mrr_usd": None,
            }
        )
    return out


async def top_workspaces(session: AsyncSession, limit: int = 10) -> list[dict[str, Any]]:
    """Heaviest tenants by run volume — who to talk to, and who to worry about."""
    result = await session.execute(
        select(
            Workspace.id,
            Workspace.name,
            Workspace.plan,
            func.count(Run.id),
            func.coalesce(func.sum(case((Run.policy_passed.is_(False), 1), else_=0)), 0),
            func.coalesce(func.sum(Run.estimated_cost_usd), 0.0),
        )
        .select_from(Workspace)
        .join(Membership, Membership.workspace_id == Workspace.id, isouter=True)
        .join(Run, Run.user_id == Membership.user_id, isouter=True)
        .group_by(Workspace.id, Workspace.name, Workspace.plan)
        .order_by(func.count(Run.id).desc())
        .limit(limit)
    )
    rows: list[dict[str, Any]] = []
    for ws_id, name, plan, runs, violations, cost in result.all():
        runs, violations = int(runs or 0), int(violations or 0)
        rows.append(
            {
                "workspace_id": ws_id,
                "name": name,
                "plan": plan,
                "runs": runs,
                "violations": violations,
                "violation_rate": round(100 * violations / runs, 1) if runs else 0.0,
                "cost_usd": round(float(cost or 0), 4),
                "quota": (plan_by_id(plan) or {}).get("monthly_runs"),
            }
        )
    return rows


async def violations_by_type(session: AsyncSession) -> list[dict[str, Any]]:
    result = await session.execute(
        select(PolicyEvaluation.policy_type, func.count())
        .where(PolicyEvaluation.passed.is_(False))
        .group_by(PolicyEvaluation.policy_type)
        .order_by(func.count().desc())
    )
    return [{"type": t, "count": int(c)} for t, c in result.all()]


async def full_report(session: AsyncSession, *, days: int = 30) -> dict[str, Any]:
    return {
        "overview": await overview(session),
        "growth": await growth(session, days=days),
        "plans": await plan_breakdown(session),
        "top_workspaces": await top_workspaces(session),
        "violations_by_type": await violations_by_type(session),
    }
