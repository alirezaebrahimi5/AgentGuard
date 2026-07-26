"""Request/response shapes for the platform console's password login."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class AdminLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class AdminUser(BaseModel):
    id: str
    email: str
    full_name: str = ""
    is_superuser: bool
    must_change_password: bool = False
    password_changed_at: datetime | None = None
    last_login_at: datetime | None = None


class AdminLoginResponse(BaseModel):
    token: str
    expires_at: datetime
    admin: AdminUser


class AdminPasswordChange(BaseModel):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=1, max_length=256)


class AdminConfigResponse(BaseModel):
    """Unauthenticated view for the console login screen."""

    password_min_length: int
    # True while the admin account still has the shipped default password, so the login
    # screen can say so out loud on a fresh install instead of leaving people guessing.
    default_password_active: bool
    environment: str
