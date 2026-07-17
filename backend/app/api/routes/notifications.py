from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import User
from app.schemas.common import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, Message, Page, build_page
from app.schemas.ops import ChannelCreate, ChannelRead
from app.security import get_current_user
from app.services import audit as audit_service
from app.services import notifications as notify_service

router = APIRouter()


@router.get("/channels", response_model=Page[ChannelRead], summary="List notification channels")
async def list_channels(
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> Page[ChannelRead]:
    channels, total = await notify_service.list_channels(
        session, user.id, limit=limit, offset=offset
    )
    return build_page(
        [ChannelRead.model_validate(c) for c in channels],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.post("/channels", response_model=ChannelRead, status_code=status.HTTP_201_CREATED,
             summary="Create a notification channel")
async def create_channel(
    payload: ChannelCreate,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> ChannelRead:
    channel = await notify_service.create_channel(session, user.id, payload.model_dump())
    await audit_service.record(
        session, user, action="channel.create", resource_type="notification_channel",
        resource_id=channel.id, metadata={"type": channel.type},
    )
    return ChannelRead.model_validate(channel)


@router.post("/channels/{channel_id}/test", response_model=Message, summary="Send a test message")
async def test_channel(
    channel_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> Message:
    channel = await notify_service.get_channel(session, user.id, channel_id)
    ok = await notify_service.test_channel(channel)
    return Message(detail="Test message sent." if ok else "Delivery failed — check the target URL.")


@router.delete("/channels/{channel_id}", response_model=Message, summary="Delete a channel")
async def delete_channel(
    channel_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> Message:
    channel = await notify_service.get_channel(session, user.id, channel_id)
    await notify_service.delete_channel(session, channel)
    await audit_service.record(
        session, user, action="channel.delete", resource_type="notification_channel",
        resource_id=channel_id,
    )
    return Message(detail="Channel deleted.")
