from __future__ import annotations

from datetime import datetime
from functools import partial

from sqlmodel import Field, SQLModel

from app.models.base import new_id, utc_timestamp, utcnow


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: str = Field(default_factory=partial(new_id, "usr"), primary_key=True)
    email: str = Field(index=True, unique=True)
    full_name: str = Field(default="")
    # Lookup handle, not the key itself: a SHA-256 digest when hash_api_keys is on, the
    # raw key when it is off (local dev). See app.security.api_key_handle.
    api_key: str = Field(index=True, unique=True)
    # Legacy bcrypt hash from before keys were stored as digests. Not written any more.
    api_key_hash: str | None = Field(default=None)
    is_active: bool = Field(default=True)
    # Platform owner: can manage every user and toggle runtime settings. Distinct from
    # the workspace "admin" role, which only governs one workspace.
    is_superuser: bool = Field(default=False)
    last_login_at: datetime | None = Field(default=None, sa_type=utc_timestamp())
    created_at: datetime = Field(default_factory=utcnow, sa_type=utc_timestamp())

    # --- Platform console credentials -------------------------------------------------
    # Only superusers have these. Customers never get a password: they sign in with an
    # email code, which cannot be guessed, reused across sites, or leaked in a dump.
    # bcrypt, because a password is low entropy and must be expensive to grind offline.
    password_hash: str | None = Field(default=None)
    password_changed_at: datetime | None = Field(default=None, sa_type=utc_timestamp())
    # Set on the bootstrapped admin so the shipped default cannot survive first contact.
    must_change_password: bool = Field(default=False)
    # Password login is guessable in a way that a 256-bit token is not, so it is the one
    # credential that needs a lockout.
    failed_login_attempts: int = Field(default=0)
    locked_until: datetime | None = Field(default=None, sa_type=utc_timestamp())
