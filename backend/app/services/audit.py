from __future__ import annotations

from datetime import timedelta
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditLog, User
from app.models.base import utcnow


async def record(
    session: AsyncSession,
    user: User,
    *,
    action: str,
    resource_type: str,
    resource_id: str | None = None,
    metadata: dict[str, Any] | None = None,
    commit: bool = True,
) -> AuditLog:
    entry = AuditLog(
        user_id=user.id,
        actor_email=user.email,
        action=action,
        resource_type=resource_type,
        resource_id=resource_id,
        metadata_json=metadata or {},
    )
    session.add(entry)
    if commit:
        await session.commit()
    return entry


async def list_logs(
    session: AsyncSession,
    user_id: str,
    *,
    action: str | None = None,
    limit: int = 100,
    offset: int = 0,
) -> tuple[list[AuditLog], int]:
    conditions = [AuditLog.user_id == user_id]
    if action:
        conditions.append(AuditLog.action == action)
    total = await session.scalar(select(func.count()).select_from(AuditLog).where(*conditions))
    result = await session.execute(
        select(AuditLog).where(*conditions).order_by(AuditLog.created_at.desc()).limit(limit).offset(offset)
    )
    return list(result.scalars().all()), int(total or 0)


async def purge_expired(
    session: AsyncSession,
    user_id: str,
    retention_days: int,
) -> dict[str, int]:
    """Delete audit logs older than retention window."""
    cutoff = utcnow() - timedelta(days=retention_days)
    count_result = await session.scalar(
        select(func.count())
        .select_from(AuditLog)
        .where(AuditLog.user_id == user_id, AuditLog.created_at < cutoff)
    )
    await session.execute(
        delete(AuditLog).where(AuditLog.user_id == user_id, AuditLog.created_at < cutoff)
    )
    await session.commit()
    return {"audit_logs_deleted": int(count_result or 0), "retention_days": retention_days}
