"""Stripe checkout integration — delegates to integrations layer."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import HTTPException, status

from app.config import Settings, get_settings
from app.integrations.stripe_billing import get_stripe_provider

logger = logging.getLogger("agentguard.billing")

PLANS = [
    {
        "id": "free",
        "name": "Free",
        "price_usd": 0,
        "monthly_runs": 1000,
        "features": ["1 workspace", "Community support"],
    },
    {
        "id": "pro",
        "name": "Pro",
        "price_usd": 49,
        "monthly_runs": 50000,
        "features": ["Alerting", "Analytics", "5 seats"],
    },
    {
        "id": "enterprise",
        "name": "Enterprise",
        "price_usd": None,
        "monthly_runs": None,
        "features": ["SSO", "Audit exports", "SLA"],
    },
]


def stripe_enabled(settings: Settings | None = None) -> bool:
    s = settings or get_settings()
    return get_stripe_provider(s).enabled()


def plan_by_id(plan_id: str) -> dict[str, Any] | None:
    return next((p for p in PLANS if p["id"] == plan_id), None)


def monthly_quota_for_plan(plan_id: str) -> int | None:
    plan = plan_by_id(plan_id)
    return plan.get("monthly_runs") if plan else None


def create_checkout_session(
    *,
    user_email: str,
    plan_id: str,
    success_url: str,
    cancel_url: str,
    settings: Settings | None = None,
) -> dict[str, Any]:
    s = settings or get_settings()
    plan = plan_by_id(plan_id)
    if plan is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Plan not found.")
    if plan_id == "free":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Free plan does not require checkout.")
    if plan_id == "enterprise":
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Contact sales for Enterprise — checkout is not self-serve.",
        )
    return get_stripe_provider(s).create_checkout_session(
        user_email=user_email,
        plan_id=plan_id,
        success_url=success_url,
        cancel_url=cancel_url,
    )


async def handle_stripe_webhook(payload: bytes, signature: str, settings: Settings | None = None) -> dict[str, Any]:
    s = settings or get_settings()
    provider = get_stripe_provider(s)
    event = provider.verify_webhook(payload, signature)
    if event.get("mock"):
        return {"processed": True, "mock": True, "plan_id": "pro"}
    event_type = event.get("type", "")
    if event_type == "checkout.session.completed":
        session = event.get("data", {}).get("object", {})
        plan_id = (session.get("metadata") or {}).get("plan_id", "pro")
        customer_email = session.get("customer_email") or session.get("customer_details", {}).get("email")
        return {
            "processed": True,
            "event": event_type,
            "plan_id": plan_id,
            "customer_email": customer_email,
        }
    return {"processed": False, "event": event_type}
