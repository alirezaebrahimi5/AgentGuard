"""Stripe billing — mock checkout in dev, live when keys are set."""

from __future__ import annotations

import logging
from typing import Any, Protocol

from fastapi import HTTPException, status

from app.config import Settings, get_settings
from app.integrations.registry import IntegrationResult, integrations_mock

logger = logging.getLogger("agentguard.integrations.stripe")


class StripeBillingProvider(Protocol):
    def enabled(self) -> bool: ...

    def create_checkout_session(
        self,
        *,
        user_email: str,
        plan_id: str,
        success_url: str,
        cancel_url: str,
    ) -> dict[str, Any]: ...

    def verify_webhook(self, payload: bytes, signature: str) -> dict[str, Any]: ...


class MockStripeBillingProvider:
    def enabled(self) -> bool:
        return False

    def create_checkout_session(
        self,
        *,
        user_email: str,
        plan_id: str,
        success_url: str,
        cancel_url: str,
    ) -> dict[str, Any]:
        return {
            "stripe_enabled": False,
            "checkout_url": None,
            "mock": True,
            "integrations_mode": "mock",
            "message": (
                "Integrations mode is mock. Set AGENTGUARD_INTEGRATIONS_MODE=live and "
                "Stripe keys to enable real checkout."
            ),
            "plan_id": plan_id,
            "preview_success_url": success_url,
        }

    def verify_webhook(self, payload: bytes, signature: str) -> dict[str, Any]:
        return {"type": "mock.checkout.completed", "mock": True, "plan_id": "pro"}


class LiveStripeBillingProvider:
    def __init__(self, settings: Settings):
        self.settings = settings

    def enabled(self) -> bool:
        return bool(self.settings.stripe_secret_key and self.settings.stripe_price_pro)

    def create_checkout_session(
        self,
        *,
        user_email: str,
        plan_id: str,
        success_url: str,
        cancel_url: str,
    ) -> dict[str, Any]:
        if not self.enabled():
            raise HTTPException(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                "Stripe live mode requires AGENTGUARD_STRIPE_SECRET_KEY and AGENTGUARD_STRIPE_PRICE_PRO.",
            )
        try:
            import stripe
        except ImportError as exc:
            raise HTTPException(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                "Stripe SDK not installed.",
            ) from exc

        stripe.api_key = self.settings.stripe_secret_key
        try:
            session = stripe.checkout.Session.create(
                mode="subscription",
                customer_email=user_email,
                line_items=[{"price": self.settings.stripe_price_pro, "quantity": 1}],
                success_url=success_url,
                cancel_url=cancel_url,
                metadata={"plan_id": plan_id},
            )
        except Exception as exc:
            logger.exception("Stripe checkout failed")
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Stripe error: {exc}") from exc

        return {
            "stripe_enabled": True,
            "checkout_url": session.url,
            "session_id": session.id,
            "mock": False,
            "integrations_mode": "live",
            "plan_id": plan_id,
        }

    def verify_webhook(self, payload: bytes, signature: str) -> dict[str, Any]:
        if not self.settings.stripe_webhook_secret:
            raise HTTPException(
                status.HTTP_503_SERVICE_UNAVAILABLE,
                "Stripe webhook secret not configured.",
            )
        try:
            import stripe
        except ImportError as exc:
            raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Stripe SDK missing.") from exc

        stripe.api_key = self.settings.stripe_secret_key
        try:
            event = stripe.Webhook.construct_event(
                payload, signature, self.settings.stripe_webhook_secret
            )
        except Exception as exc:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Invalid webhook: {exc}") from exc
        return dict(event)


def get_stripe_provider(settings: Settings | None = None) -> StripeBillingProvider:
    s = settings or get_settings()
    if integrations_mock(s):
        return MockStripeBillingProvider()
    return LiveStripeBillingProvider(s)
