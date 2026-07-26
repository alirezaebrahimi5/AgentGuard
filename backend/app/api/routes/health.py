from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import PlainTextResponse
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app import __version__
from app.ai import provider as ai_provider
from app.config import get_settings
from app.db import get_session
from app.metrics import render_prometheus

router = APIRouter()


@router.get("/health", summary="Liveness probe")
async def health() -> dict[str, str]:
    return {"status": "ok", "version": __version__}


@router.get("/ready", summary="Readiness probe (checks DB)")
async def ready(session: AsyncSession = Depends(get_session)) -> dict[str, str]:
    await session.execute(text("SELECT 1"))
    return {"status": "ready"}


@router.get("/integrations", summary="Third-party integration mode")
async def integrations_status() -> dict[str, object]:
    s = get_settings()
    return {
        "integrations_mode": s.integrations_mode,
        "mock": s.integrations_mock,
        "stripe_configured": bool(s.stripe_secret_key),
        "email_configured": bool(s.resend_api_key or s.smtp_host),
        "llm_provider": s.llm_provider,
        "llm_configured": ai_provider.get_provider() is not None,
        "llm_model": s.gemini_model if s.llm_provider == "gemini" else "",
    }


@router.get("/metrics", summary="Prometheus metrics", response_class=PlainTextResponse)
async def metrics() -> PlainTextResponse:
    return PlainTextResponse(render_prometheus(), media_type="text/plain; version=0.0.4")
