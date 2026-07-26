"""Shared model helpers."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:24]}"


def utc_timestamp() -> DateTime:
    """Column type for every timestamp in the schema: ``TIMESTAMP WITH TIME ZONE``.

    :func:`utcnow` produces aware datetimes, and Postgres refuses to store one in a naive
    ``TIMESTAMP`` column — it fails at insert with "can't subtract offset-naive and
    offset-aware datetimes". SQLite accepts either, so a missing one of these is invisible
    until the app meets a real database.

    A fresh instance per column rather than a shared constant, so nothing can be mutated
    on one table's type and quietly affect another's.
    """
    return DateTime(timezone=True)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def as_utc(value: datetime) -> datetime:
    """Normalise a timestamp read back from the database to aware UTC.

    SQLite drops ``tzinfo`` on the way out while Postgres keeps it, so comparing a stored
    timestamp against :func:`utcnow` raises ``TypeError`` on one backend and not the
    other. Every expiry check goes through here.
    """
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)
