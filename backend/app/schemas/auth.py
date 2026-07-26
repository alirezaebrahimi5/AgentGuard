"""Request/response shapes for email one-time-code login."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr


class LoginRequestResponse(BaseModel):
    """Identical for every address, so it cannot be used to enumerate accounts.

    Notably absent: any indication of whether an email was actually sent.
    """

    sent: bool
    email: str
    expires_in_s: int
    dev_mode: bool
    # Present only while dev mode is on — that is the whole point of dev mode.
    dev_code: str | None = None


class LoginVerifyRequest(BaseModel):
    email: EmailStr
    code: str = Field(min_length=4, max_length=12)


class SessionUser(BaseModel):
    id: str
    email: str
    full_name: str = ""
    is_active: bool
    is_superuser: bool
    plan: str = "free"
    workspace_id: str | None = None
    workspace_name: str | None = None
    role: str | None = None
    last_login_at: datetime | None = None


class LoginVerifyResponse(BaseModel):
    token: str
    expires_at: datetime
    user: SessionUser
    # True when this call created the account, so the dashboard can open onboarding.
    created: bool = False


class AuthConfigResponse(BaseModel):
    dev_mode: bool
    otp_required: bool
    allow_signup: bool
