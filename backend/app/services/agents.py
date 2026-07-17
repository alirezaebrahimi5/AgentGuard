from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Agent


async def create_agent(
    session: AsyncSession, user_id: str, *, name: str, framework: str | None, description: str | None
) -> Agent:
    agent = Agent(user_id=user_id, name=name, framework=framework, description=description)
    session.add(agent)
    await session.commit()
    await session.refresh(agent)
    return agent


async def get_or_create_by_name(session: AsyncSession, user_id: str, name: str) -> Agent:
    result = await session.execute(
        select(Agent).where(Agent.user_id == user_id, Agent.name == name)
    )
    agent = result.scalar_one_or_none()
    if agent:
        return agent
    return await create_agent(session, user_id, name=name, framework=None, description=None)


async def get_agent(session: AsyncSession, user_id: str, agent_id: str) -> Agent:
    result = await session.execute(
        select(Agent).where(Agent.id == agent_id, Agent.user_id == user_id)
    )
    agent = result.scalar_one_or_none()
    if agent is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Agent not found.")
    return agent


async def list_agents(
    session: AsyncSession,
    user_id: str,
    *,
    search: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Agent], int]:
    from sqlalchemy import func

    conditions = [Agent.user_id == user_id]
    if search:
        conditions.append(Agent.name.ilike(f"%{search.strip()}%"))
    total = await session.scalar(select(func.count()).select_from(Agent).where(*conditions))
    result = await session.execute(
        select(Agent)
        .where(*conditions)
        .order_by(Agent.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars().all()), int(total or 0)
