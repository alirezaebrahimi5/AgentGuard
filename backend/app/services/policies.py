from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Policy, PolicyVersion
from app.services.policy_engine import PolicySpec


async def _snapshot(session: AsyncSession, policy: Policy, changed_by: str) -> None:
    """Append an immutable version snapshot for a policy."""
    current_max = await session.scalar(
        select(func.coalesce(func.max(PolicyVersion.version), 0)).where(
            PolicyVersion.policy_id == policy.id
        )
    )
    session.add(
        PolicyVersion(
            policy_id=policy.id,
            version=int(current_max or 0) + 1,
            name=policy.name,
            type=policy.type,
            severity=policy.severity,
            enabled=policy.enabled,
            config=policy.config or {},
            changed_by=changed_by,
        )
    )


async def create_policy(session: AsyncSession, user_id: str, data: dict, changed_by: str = "") -> Policy:
    policy = Policy(user_id=user_id, **data)
    session.add(policy)
    await session.flush()
    await _snapshot(session, policy, changed_by)
    await session.commit()
    await session.refresh(policy)
    return policy


async def list_versions(session: AsyncSession, policy_id: str) -> list[PolicyVersion]:
    result = await session.execute(
        select(PolicyVersion)
        .where(PolicyVersion.policy_id == policy_id)
        .order_by(PolicyVersion.version.desc())
    )
    return list(result.scalars().all())


async def get_policy(session: AsyncSession, user_id: str, policy_id: str) -> Policy:
    result = await session.execute(
        select(Policy).where(Policy.id == policy_id, Policy.user_id == user_id)
    )
    policy = result.scalar_one_or_none()
    if policy is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Policy not found.")
    return policy


async def list_policies(
    session: AsyncSession,
    user_id: str,
    *,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Policy], int]:
    total = await session.scalar(
        select(func.count()).select_from(Policy).where(Policy.user_id == user_id)
    )
    result = await session.execute(
        select(Policy)
        .where(Policy.user_id == user_id)
        .order_by(Policy.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars().all()), int(total or 0)


async def all_policies(session: AsyncSession, user_id: str) -> list[Policy]:
    """Unpaginated list for policy evaluation / test endpoints."""
    result = await session.execute(
        select(Policy).where(Policy.user_id == user_id).order_by(Policy.created_at.desc())
    )
    return list(result.scalars().all())


async def update_policy(
    session: AsyncSession, policy: Policy, changes: dict, changed_by: str = ""
) -> Policy:
    for key, value in changes.items():
        setattr(policy, key, value)
    session.add(policy)
    await session.flush()
    await _snapshot(session, policy, changed_by)
    await session.commit()
    await session.refresh(policy)
    return policy


async def delete_policy(session: AsyncSession, policy: Policy) -> None:
    await session.delete(policy)
    await session.commit()


async def applicable_policies(
    session: AsyncSession, user_id: str, agent_id: str | None
) -> list[Policy]:
    """Enabled policies scoped to the agent or applying to all agents (agent_id NULL)."""
    conditions = [Policy.agent_id.is_(None)]
    if agent_id is not None:
        conditions.append(Policy.agent_id == agent_id)
    result = await session.execute(
        select(Policy).where(
            Policy.user_id == user_id,
            Policy.enabled.is_(True),
            or_(*conditions),
        )
    )
    return list(result.scalars().all())


def to_spec(policy: Policy) -> PolicySpec:
    return PolicySpec(
        id=policy.id,
        type=policy.type,
        config=policy.config or {},
        severity=policy.severity,
        enabled=policy.enabled,
    )
