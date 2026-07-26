"""Platform-level tables: runtime settings, login codes, and human sessions."""

from __future__ import annotations

from datetime import datetime
from functools import partial

from sqlmodel import Field, SQLModel

from app.models.base import new_id, utc_timestamp, utcnow


class PlatformSetting(SQLModel, table=True):
    """Runtime configuration the owner can change without a redeploy.

    Key/value rather than columns: these are operator switches, they change rarely, and
    a new one should not need a schema patch. Values are JSON-encoded strings.
    """

    __tablename__ = "platform_settings"

    key: str = Field(primary_key=True)
    value: str = Field(default="")
    updated_at: datetime = Field(default_factory=utcnow, sa_type=utc_timestamp())
    updated_by: str = Field(default="")


class LoginCode(SQLModel, table=True):
    """A one-time email code.

    Only the hash is stored — a leaked database read must not hand over live codes.
    ``attempts`` bounds brute force; ``consumed_at`` makes a code strictly single-use.
    """

    __tablename__ = "login_codes"

    id: str = Field(default_factory=partial(new_id, "otp"), primary_key=True)
    email: str = Field(index=True)
    code_hash: str
    expires_at: datetime = Field(sa_type=utc_timestamp())
    consumed_at: datetime | None = Field(default=None, sa_type=utc_timestamp())
    attempts: int = Field(default=0)
    request_ip: str = Field(default="")
    created_at: datetime = Field(default_factory=utcnow, sa_type=utc_timestamp())


# Which surface a session may talk to. The two dashboards are separate products with
# separate logins, so a token minted by one is refused by the other: stealing a customer
# session must not hand over the platform console, and an admin browsing the console must
# not be carrying a credential that reads customer data.
SCOPE_APP = "app"
SCOPE_PLATFORM = "platform"


class AuthSession(SQLModel, table=True):
    """A logged-in browser session.

    Opaque token hashed at rest. Named ``AuthSession`` so it never reads as a SQLAlchemy
    session at a call site.
    """

    __tablename__ = "auth_sessions"

    id: str = Field(default_factory=partial(new_id, "ses"), primary_key=True)
    user_id: str = Field(foreign_key="users.id", index=True)
    token_hash: str = Field(index=True)
    scope: str = Field(default=SCOPE_APP, index=True)
    expires_at: datetime = Field(sa_type=utc_timestamp())
    revoked_at: datetime | None = Field(default=None, sa_type=utc_timestamp())
    user_agent: str = Field(default="")
    created_at: datetime = Field(default_factory=utcnow, sa_type=utc_timestamp())
    last_seen_at: datetime = Field(default_factory=utcnow, sa_type=utc_timestamp())
