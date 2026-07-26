from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import User
from app.schemas.policy import VerdictRead
from app.schemas.run import ReplayRequest, ReplayResponse, RunRead
from app.security import get_current_user
from app.services import replay as replay_service

router = APIRouter()


@router.post("", response_model=ReplayResponse, summary="Replay a recorded run")
async def replay(
    payload: ReplayRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> ReplayResponse:
    original, replayed, diffs, verdicts, llm = await replay_service.replay_run(
        session,
        user.id,
        run_id=payload.run_id,
        new_model=payload.new_model,
        modifications=payload.modifications,
        regenerate=payload.regenerate,
    )
    return ReplayResponse(
        original=RunRead.model_validate(original),
        replayed=RunRead.model_validate(replayed),
        diffs=diffs,
        verdicts=[VerdictRead(**v.__dict__) for v in verdicts],
        regenerated=bool(llm.get("regenerated")),
        llm=llm,
    )
