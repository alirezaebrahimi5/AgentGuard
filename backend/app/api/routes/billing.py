"""Billing & usage endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import get_session
from app.models import User
from app.rbac import require_permission
from app.security import get_current_user
from app.services import analytics as analytics_service
from app.services import billing as billing_service
from app.services import workspace as workspace_service

router = APIRouter()


class CheckoutRequest(BaseModel):
    plan_id: str = Field(default="pro", pattern="^(pro)$")


@router.get("/plans", summary="Available plans")
async def plans(
    user: User = Depends(get_current_user),
    _ctx=Depends(require_permission("billing:read")),
) -> list[dict[str, Any]]:
    return billing_service.PLANS


@router.get("/usage", summary="Current usage vs. plan quota")
async def usage(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    _ctx=Depends(require_permission("billing:read")),
) -> dict[str, Any]:
    settings = get_settings()
    stats = await analytics_service.summary(session, user.id)
    ws = await workspace_service.get_or_create_personal(session, user)
    plan = billing_service.plan_by_id(ws.plan) or billing_service.PLANS[0]
    quota = plan.get("monthly_runs")
    return {
        "plan": ws.plan,
        "runs_used": stats["total_runs"],
        "runs_quota": quota,
        "cost_tracked_usd": stats["total_cost_usd"],
        "stripe_enabled": billing_service.stripe_enabled(settings),
        "integrations_mode": settings.integrations_mode,
    }


@router.post("/checkout", summary="Create Stripe Checkout session (Pro plan)")
async def checkout(
    payload: CheckoutRequest,
    user: User = Depends(get_current_user),
    _ctx=Depends(require_permission("billing:write")),
) -> dict[str, Any]:
    settings = get_settings()
    base = settings.frontend_url.rstrip("/")
    return billing_service.create_checkout_session(
        user_email=user.email,
        plan_id=payload.plan_id,
        success_url=f"{base}/settings?tab=Billing&checkout=success",
        cancel_url=f"{base}/settings?tab=Billing&checkout=cancel",
        settings=settings,
    )


@router.post("/webhook", summary="Stripe webhook (live mode)")
async def stripe_webhook(request: Request, session: AsyncSession = Depends(get_session)) -> dict[str, Any]:
    settings = get_settings()
    payload = await request.body()
    signature = request.headers.get("Stripe-Signature", "")
    result = await billing_service.handle_stripe_webhook(payload, signature)
    if result.get("processed") and result.get("customer_email"):
        await workspace_service.upgrade_workspace_plan(
            session,
            customer_email=result["customer_email"],
            plan_id=result.get("plan_id", "pro"),
        )
    return result
