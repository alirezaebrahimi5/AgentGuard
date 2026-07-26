"""Plans, checkout, and the simulated gateway used while testing.

Two ways to buy exist and they are chosen in a fixed order:

``stripe``
    Real money. Used whenever Stripe keys are configured.
``mock``
    A simulated payment that upgrades the plan without charging anything. Available
    **only while dev mode is on**, which is itself refused in production unless
    explicitly unlocked. Without that fence, an unconfigured deployment would be handing
    out paid plans to anyone who asked.

If neither is available, checkout fails loudly rather than pretending to succeed.
"""

from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings, get_settings
from app.integrations.stripe_billing import get_stripe_provider
from app.models import MockCheckout, User
from app.models.base import as_utc, utcnow
from app.models.billing import CHECKOUT_CANCELLED, CHECKOUT_PAID, CHECKOUT_PENDING

logger = logging.getLogger("agentguard.billing")

# A simulated checkout that nobody finishes is abandoned rather than left open forever.
MOCK_CHECKOUT_TTL_MINUTES = 30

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


def is_purchasable(plan_id: str) -> bool:
    """Free needs no checkout; Enterprise is negotiated, not bought from a button."""
    plan = plan_by_id(plan_id)
    return bool(plan and isinstance(plan.get("price_usd"), (int, float)) and plan["price_usd"] > 0)


async def checkout_method(session: AsyncSession, settings: Settings | None = None) -> str:
    """Which gateway a purchase would use right now: ``stripe``, ``mock``, or ``none``."""
    s = settings or get_settings()
    if stripe_enabled(s):
        return "stripe"
    # Imported here: platform settings import billing for the plan list.
    from app.services import platform as platform_service

    if await platform_service.is_dev_mode(session):
        return "mock"
    return "none"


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


async def _require_dev_mode(session: AsyncSession) -> None:
    from app.services import platform as platform_service

    if not await platform_service.is_dev_mode(session):
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "The test payment gateway only works while dev mode is on. Ask the platform "
            "owner to enable it, or configure Stripe for real payments.",
        )


async def start_mock_checkout(
    session: AsyncSession, *, user: User, plan_id: str
) -> MockCheckout:
    """Open a simulated payment. Charges nothing; upgrades nothing until completed."""
    await _require_dev_mode(session)
    plan = plan_by_id(plan_id)
    if plan is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Plan not found.")
    if not is_purchasable(plan_id):
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, f"The {plan['name']} plan is not bought by checkout."
        )

    checkout = MockCheckout(
        user_id=user.id, plan_id=plan_id, amount_usd=float(plan["price_usd"])
    )
    session.add(checkout)
    await session.commit()
    await session.refresh(checkout)
    logger.info("Mock checkout %s opened for %s (%s).", checkout.id, user.email, plan_id)
    return checkout


async def get_mock_checkout(
    session: AsyncSession, *, user: User, checkout_id: str
) -> MockCheckout:
    checkout = await session.get(MockCheckout, checkout_id)
    # One 404 for "does not exist" and "is not yours": a stranger should not be able to
    # probe for other people's checkout ids.
    if checkout is None or checkout.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Checkout not found.")
    return checkout


def _expired(checkout: MockCheckout) -> bool:
    age = utcnow() - as_utc(checkout.created_at)
    return age > timedelta(minutes=MOCK_CHECKOUT_TTL_MINUTES)


async def complete_mock_checkout(
    session: AsyncSession, *, user: User, checkout_id: str
) -> tuple[MockCheckout, str]:
    """Mark a simulated payment paid and move the workspace onto the plan.

    Single-use: a checkout that has already been paid or cancelled is refused, so the
    same "payment" cannot be replayed. Dev mode is re-checked here rather than trusted
    from when the checkout was opened — the owner may have turned it off in between, and
    that should stop the purchase.
    """
    await _require_dev_mode(session)
    checkout = await get_mock_checkout(session, user=user, checkout_id=checkout_id)

    if checkout.status == CHECKOUT_PAID:
        raise HTTPException(status.HTTP_409_CONFLICT, "This checkout was already paid.")
    if checkout.status == CHECKOUT_CANCELLED:
        raise HTTPException(status.HTTP_409_CONFLICT, "This checkout was cancelled.")
    if _expired(checkout):
        checkout.status = CHECKOUT_CANCELLED
        session.add(checkout)
        await session.commit()
        raise HTTPException(status.HTTP_410_GONE, "This checkout expired. Start a new one.")

    checkout.status = CHECKOUT_PAID
    checkout.completed_at = utcnow()
    session.add(checkout)

    from app.services import workspace as workspace_service

    ws = await workspace_service.get_or_create_personal(session, user)
    previous = ws.plan
    ws.plan = checkout.plan_id
    session.add(ws)
    await session.commit()
    await session.refresh(checkout)

    logger.info(
        "Mock checkout %s paid: %s moved from %s to %s.",
        checkout.id,
        user.email,
        previous,
        checkout.plan_id,
    )
    return checkout, previous


async def cancel_mock_checkout(
    session: AsyncSession, *, user: User, checkout_id: str
) -> MockCheckout:
    checkout = await get_mock_checkout(session, user=user, checkout_id=checkout_id)
    if checkout.status == CHECKOUT_PENDING:
        checkout.status = CHECKOUT_CANCELLED
        session.add(checkout)
        await session.commit()
        await session.refresh(checkout)
    return checkout


async def switch_to_free(session: AsyncSession, *, user: User) -> str:
    """Drop back to the free plan.

    Gated the same way as buying, because in a Stripe deployment cancelling has to go
    through Stripe to actually stop the billing — silently flipping the column here would
    give away a paid plan's worth of quota while the subscription kept charging.
    """
    await _require_dev_mode(session)
    from app.services import workspace as workspace_service

    ws = await workspace_service.get_or_create_personal(session, user)
    previous = ws.plan
    ws.plan = "free"
    session.add(ws)
    await session.commit()
    return previous


async def pending_checkout_for(session: AsyncSession, user: User) -> MockCheckout | None:
    """The most recent unfinished checkout, so the UI can offer to resume it."""
    result = await session.execute(
        select(MockCheckout)
        .where(MockCheckout.user_id == user.id, MockCheckout.status == CHECKOUT_PENDING)
        .order_by(MockCheckout.created_at.desc())
        .limit(1)
    )
    checkout = result.scalar_one_or_none()
    return None if checkout is None or _expired(checkout) else checkout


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
