from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import User
from app.schemas.agent import AgentCreate, AgentRead
from app.schemas.common import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, Page, build_page
from app.rbac import require_permission
from app.security import get_current_user
from app.services import agents as agents_service

router = APIRouter()


@router.get("", response_model=Page[AgentRead], summary="List agents", dependencies=[Depends(require_permission("agents:read"))])
async def list_agents(
    search: str | None = Query(default=None, description="Filter by agent name"),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> Page[AgentRead]:
    agents, total = await agents_service.list_agents(
        session, user.id, search=search, limit=limit, offset=offset
    )
    return build_page(
        [AgentRead.model_validate(a) for a in agents],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=AgentRead, status_code=status.HTTP_201_CREATED, summary="Register agent", dependencies=[Depends(require_permission("agents:write"))])
async def create_agent(
    payload: AgentCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> AgentRead:
    agent = await agents_service.create_agent(
        session,
        user.id,
        name=payload.name,
        framework=payload.framework,
        description=payload.description,
    )
    return AgentRead.model_validate(agent)


@router.get("/{agent_id}", response_model=AgentRead, summary="Get agent")
async def get_agent(
    agent_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> AgentRead:
    agent = await agents_service.get_agent(session, user.id, agent_id)
    return AgentRead.model_validate(agent)
