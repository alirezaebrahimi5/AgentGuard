"""Billing tables."""

from __future__ import annotations

from datetime import datetime
from functools import partial

from sqlmodel import Field, SQLModel

from app.models.base import new_id, utc_timestamp, utcnow

CHECKOUT_PENDING = "pending"
CHECKOUT_PAID = "paid"
CHECKOUT_CANCELLED = "cancelled"


class MockCheckout(SQLModel, table=True):
    """A simulated payment, used when dev mode is on and Stripe is not configured.

    A row rather than a signed token, for two reasons: completing one has to be strictly
    single-use (otherwise the same "payment" could be replayed to keep re-upgrading), and
    an operator looking at a surprise plan change deserves to find a record of where it
    came from.

    Nothing here ever touches a real card. The whole table exists so the purchase flow can
    be exercised end to end without a payment provider.
    """

    __tablename__ = "mock_checkouts"

    id: str = Field(default_factory=partial(new_id, "mck"), primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    plan_id: str
    amount_usd: float = Field(default=0.0)
    status: str = Field(default=CHECKOUT_PENDING, index=True)
    created_at: datetime = Field(default_factory=utcnow, sa_type=utc_timestamp())
    completed_at: datetime | None = Field(default=None, sa_type=utc_timestamp())
