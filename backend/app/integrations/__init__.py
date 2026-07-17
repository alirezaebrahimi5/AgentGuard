"""Third-party integration providers (mock vs live).

Set ``AGENTGUARD_INTEGRATIONS_MODE=mock`` for local dev without external keys.
Set ``AGENTGUARD_INTEGRATIONS_MODE=live`` to use credentials from .env.
"""

from app.integrations.email import EmailProvider, get_email_provider
from app.integrations.registry import IntegrationResult, integrations_mock, is_live
from app.integrations.stripe_billing import StripeBillingProvider, get_stripe_provider

__all__ = [
    "EmailProvider",
    "StripeBillingProvider",
    "IntegrationResult",
    "get_email_provider",
    "get_stripe_provider",
    "integrations_mock",
    "is_live",
]
