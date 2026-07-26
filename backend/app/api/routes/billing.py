"""Billing, usage, and checkout."""

from __future__ import annotations

from datetime import datetime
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
from app.services import audit as audit_service
from app.services import billing as billing_service
from app.services import workspace as workspace_service

router = APIRouter()


class CheckoutRequest(BaseModel):
    # Any plan the catalogue says is purchasable; the service rejects the rest with a
    # message that explains why rather than a bare validation error.
    plan_id: str = Field(default="pro", max_length=40)


class CheckoutSessionResponse(BaseModel):
    id: str
    plan_id: str
    plan_name: str
    amount_usd: float
    status: str
    created_at: datetime
    expires_in_s: int


@router.get("/plans", summary="Available plans")
async def plans(
    user: User = Depends(get_current_user),
    _ctx=Depends(require_permission("billing:read")),
) -> list[dict[str, Any]]:
    return billing_service.PLANS


@router.get("/usage", summary="Current plan, usage, and how to buy")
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
    method = await billing_service.checkout_method(session, settings)
    pending = await billing_service.pending_checkout_for(session, user)

    return {
        "plan": ws.plan,
        "plan_name": plan["name"],
        "plan_price_usd": plan.get("price_usd"),
        "runs_used": stats["total_runs"],
        "runs_quota": quota,
        "cost_tracked_usd": stats["total_cost_usd"],
        "stripe_enabled": billing_service.stripe_enabled(settings),
        "integrations_mode": settings.integrations_mode,
        # "stripe" | "mock" | "none" — the UI uses this to decide what to promise.
        "checkout_method": method,
        "can_upgrade": method != "none",
        "pending_checkout_id": pending.id if pending else None,
    }


@router.post("/checkout", summary="Start a purchase")
async def checkout(
    payload: CheckoutRequest,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    _ctx=Depends(require_permission("billing:write")),
) -> dict[str, Any]:
    """Real Stripe when it is configured, the simulated gateway when dev mode is on."""
    settings = get_settings()
    base = settings.frontend_url.rstrip("/")
    method = await billing_service.checkout_method(session, settings)

    if method == "stripe":
        return billing_service.create_checkout_session(
            user_email=user.email,
            plan_id=payload.plan_id,
            success_url=f"{base}/billing?checkout=success",
            cancel_url=f"{base}/billing?checkout=cancel",
            settings=settings,
        )

    if method == "mock":
        record = await billing_service.start_mock_checkout(
            session, user=user, plan_id=payload.plan_id
        )
        await audit_service.record(
            session,
            user,
            action="billing.checkout_started",
            resource_type="checkout",
            resource_id=record.id,
            metadata={"plan": record.plan_id, "gateway": "mock"},
        )
        return {
            "stripe_enabled": False,
            "mock": True,
            "checkout_url": f"{base}/billing/checkout/{record.id}",
            "session_id": record.id,
            "plan_id": record.plan_id,
            "integrations_mode": settings.integrations_mode,
            "message": "Dev mode is on, so this is a simulated payment. No card is charged.",
        }

    # Nothing configured. Say so instead of returning a success-shaped body with no URL.
    return {
        "stripe_enabled": False,
        "mock": False,
        "checkout_url": None,
        "plan_id": payload.plan_id,
        "integrations_mode": settings.integrations_mode,
        "message": (
            "No payment gateway is available. Configure Stripe, or ask the platform owner "
            "to turn on dev mode to try the simulated one."
        ),
    }


@router.get(
    "/checkout/{checkout_id}",
    response_model=CheckoutSessionResponse,
    summary="Look up a simulated checkout",
)
async def get_checkout(
    checkout_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    _ctx=Depends(require_permission("billing:read")),
) -> CheckoutSessionResponse:
    record = await billing_service.get_mock_checkout(
        session, user=user, checkout_id=checkout_id
    )
    plan = billing_service.plan_by_id(record.plan_id) or {"name": record.plan_id}
    return CheckoutSessionResponse(
        id=record.id,
        plan_id=record.plan_id,
        plan_name=plan["name"],
        amount_usd=record.amount_usd,
        status=record.status,
        created_at=record.created_at,
        expires_in_s=billing_service.MOCK_CHECKOUT_TTL_MINUTES * 60,
    )


@router.post("/checkout/{checkout_id}/complete", summary="Pay a simulated checkout")
async def complete_checkout(
    checkout_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    _ctx=Depends(require_permission("billing:write")),
) -> dict[str, Any]:
    record, previous = await billing_service.complete_mock_checkout(
        session, user=user, checkout_id=checkout_id
    )
    await audit_service.record(
        session,
        user,
        action="billing.plan_changed",
        resource_type="checkout",
        resource_id=record.id,
        metadata={"from": previous, "to": record.plan_id, "gateway": "mock"},
    )
    return {
        "paid": True,
        "plan": record.plan_id,
        "previous_plan": previous,
        "message": f"You are now on the {record.plan_id} plan. No card was charged.",
    }


@router.post("/checkout/{checkout_id}/cancel", summary="Abandon a simulated checkout")
async def cancel_checkout(
    checkout_id: str,
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    _ctx=Depends(require_permission("billing:write")),
) -> dict[str, Any]:
    record = await billing_service.cancel_mock_checkout(
        session, user=user, checkout_id=checkout_id
    )
    return {"cancelled": True, "status": record.status}


@router.post("/downgrade", summary="Return to the free plan")
async def downgrade(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
    _ctx=Depends(require_permission("billing:write")),
) -> dict[str, Any]:
    previous = await billing_service.switch_to_free(session, user=user)
    await audit_service.record(
        session,
        user,
        action="billing.plan_changed",
        resource_type="workspace",
        resource_id=user.id,
        metadata={"from": previous, "to": "free", "gateway": "mock"},
    )
    return {"plan": "free", "previous_plan": previous}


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
