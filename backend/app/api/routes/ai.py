"""AI provider status and ad-hoc judge preview."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.ai import provider as ai_provider
from app.ai.judge import DEFAULT_RULE, judge_run
from app.models import User
from app.security import get_current_user

router = APIRouter()


class JudgePreviewRequest(BaseModel):
    """Try a rule against sample content before saving it as a policy."""

    rule: str = Field(default=DEFAULT_RULE, max_length=4000)
    content: str = Field(min_length=1, max_length=20_000)
    tools: str = ""
    model: str = ""
    min_confidence: float = Field(default=0.6, ge=0.0, le=1.0)


class JudgePreviewResponse(BaseModel):
    passed: bool
    message: str
    details: dict[str, Any]


@router.get("/status", summary="LLM provider status")
async def ai_status(user: User = Depends(get_current_user)) -> dict[str, Any]:
    return ai_provider.status()


@router.post("/judge", response_model=JudgePreviewResponse, summary="Preview an LLM judge rule")
async def judge_preview(
    payload: JudgePreviewRequest,
    user: User = Depends(get_current_user),
) -> JudgePreviewResponse:
    if ai_provider.get_provider() is None:
        raise HTTPException(
            503, "No LLM provider configured. Set AGENTGUARD_LLM_PROVIDER and GOOGLE_API_KEY."
        )
    outcome = await judge_run(
        rule=payload.rule,
        content=payload.content,
        tools=payload.tools,
        model=payload.model,
        config={"min_confidence": payload.min_confidence},
    )
    return JudgePreviewResponse(
        passed=outcome.passed, message=outcome.message, details=outcome.details
    )
