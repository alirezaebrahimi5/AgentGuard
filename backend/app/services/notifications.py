from __future__ import annotations

import logging
from typing import Any

import httpx
from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.integrations.email import get_email_provider
from app.models import NotificationChannel

logger = logging.getLogger("agentguard.notify")

_SEVERITY_RANK = {"low": 0, "medium": 1, "high": 2, "critical": 3}


async def list_channels(
    session: AsyncSession,
    user_id: str,
    *,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[NotificationChannel], int]:
    total = await session.scalar(
        select(func.count())
        .select_from(NotificationChannel)
        .where(NotificationChannel.user_id == user_id)
    )
    result = await session.execute(
        select(NotificationChannel)
        .where(NotificationChannel.user_id == user_id)
        .order_by(NotificationChannel.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars().all()), int(total or 0)


async def all_channels(session: AsyncSession, user_id: str) -> list[NotificationChannel]:
    result = await session.execute(
        select(NotificationChannel).where(NotificationChannel.user_id == user_id)
    )
    return list(result.scalars().all())


async def create_channel(session: AsyncSession, user_id: str, data: dict) -> NotificationChannel:
    channel = NotificationChannel(user_id=user_id, **data)
    session.add(channel)
    await session.commit()
    await session.refresh(channel)
    return channel


async def get_channel(session: AsyncSession, user_id: str, channel_id: str) -> NotificationChannel:
    result = await session.execute(
        select(NotificationChannel).where(
            NotificationChannel.id == channel_id, NotificationChannel.user_id == user_id
        )
    )
    channel = result.scalar_one_or_none()
    if channel is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Channel not found.")
    return channel


async def delete_channel(session: AsyncSession, channel: NotificationChannel) -> None:
    await session.delete(channel)
    await session.commit()


def _format_payload(channel: NotificationChannel, text: str) -> dict[str, Any]:
    if channel.type == "slack":
        return {"text": text}
    if channel.type == "discord":
        return {"content": text}
    return {"message": text}


async def _send(channel: NotificationChannel, text: str, *, subject: str = "AgentGuard alert") -> bool:
    if channel.type == "email":
        provider = get_email_provider()
        result = await provider.send(to=channel.target, subject=subject, body=text)
        if not result.ok:
            logger.warning("Email notification failed: %s", result.message)
        return result.ok
    if not channel.target:
        logger.warning("Channel %s has no target; skipping.", channel.id)
        return False
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(channel.target, json=_format_payload(channel, text))
        return resp.status_code < 400
    except httpx.HTTPError as exc:
        logger.warning("Notification to %s failed: %s", channel.id, exc)
        return False


async def dispatch_violations(
    session: AsyncSession,
    user_id: str,
    *,
    agent_name: str,
    run_id: str,
    violations: list[dict[str, Any]],
) -> None:
    if not violations:
        return
    channels = [c for c in await all_channels(session, user_id) if c.enabled]
    if not channels:
        return

    worst = max((_SEVERITY_RANK.get(v.get("severity", "high"), 2) for v in violations), default=2)
    lines = [f"• [{v.get('severity')}] {v.get('policy_type')}: {v.get('message')}" for v in violations]
    text = (
        f":shield: *AgentGuard* — {len(violations)} policy violation(s) on agent "
        f"*{agent_name}* (run `{run_id}`)\n" + "\n".join(lines)
    )
    for channel in channels:
        if worst < _SEVERITY_RANK.get(channel.min_severity, 2):
            continue
        await _send(channel, text)


async def test_channel(channel: NotificationChannel) -> bool:
    return await _send(channel, ":shield: AgentGuard test message — your channel is connected.")


async def send_invite_email(*, to: str, invite_url: str, workspace_name: str, role: str) -> bool:
    settings = get_settings()
    body = (
        f"You've been invited to join the AgentGuard workspace \"{workspace_name}\" as {role}.\n\n"
        f"Accept your invite:\n{invite_url}\n\n"
        f"— AgentGuard"
    )
    provider = get_email_provider()
    result = await provider.send(
        to=to,
        subject=f"Join {workspace_name} on AgentGuard",
        body=body,
    )
    return result.ok
