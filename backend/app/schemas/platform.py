"""Schemas for the platform owner console."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, EmailStr, Field


class PlatformSettingsResponse(BaseModel):
    dev_mode: bool
    dev_mode_permitted: bool
    allow_signup: bool
    environment: str
    otp_ttl_minutes: int
    session_ttl_hours: int
    email_configured: bool
    integrations_mode: str


class PlatformSettingsUpdate(BaseModel):
    """Every field is optional so the console can toggle one switch at a time."""

    dev_mode: bool | None = None
    allow_signup: bool | None = None


class PlatformUser(BaseModel):
    id: str
    email: str
    full_name: str = ""
    is_active: bool
    is_superuser: bool
    created_at: datetime
    last_login_at: datetime | None = None
    workspace_id: str
    workspace_name: str
    plan: str
    role: str | None = None
    run_count: int = 0


class PlatformUserCreate(BaseModel):
    email: EmailStr
    full_name: str = ""
    plan: str = "free"
    role: str = "admin"
    is_superuser: bool = False


class PlatformUserCreated(BaseModel):
    user: PlatformUser
    # Returned once at creation; the platform never stores a readable copy.
    api_key: str


class PlatformUserUpdate(BaseModel):
    plan: str | None = None
    role: str | None = None
    is_active: bool | None = None
    is_superuser: bool | None = None
    full_name: str | None = None


class PlatformStats(BaseModel):
    total_users: int
    active_users: int
    total_runs: int
    workspaces_by_plan: dict[str, int] = Field(default_factory=dict)


class PlatformUserPassword(BaseModel):
    password: str = Field(min_length=1, max_length=256)


class PlatformOverview(BaseModel):
    settings: PlatformSettingsResponse
    stats: PlatformStats
    plans: list[dict[str, Any]]


class AnalyticsOverview(BaseModel):
    total_users: int
    active_users: int
    new_users_7d: int
    signed_in_7d: int
    total_workspaces: int
    total_agents: int
    total_runs: int
    runs_24h: int
    violations: int
    violations_24h: int
    violation_rate: float
    total_cost_usd: float


class GrowthPoint(BaseModel):
    date: str
    signups: int
    runs: int
    violations: int
    cost_usd: float


class PlanBreakdown(BaseModel):
    plan: str
    name: str
    price_usd: float | None = None
    workspaces: int
    # Null for plans priced per contract rather than per seat.
    mrr_usd: float | None = None


class WorkspaceUsage(BaseModel):
    workspace_id: str
    name: str
    plan: str
    runs: int
    violations: int
    violation_rate: float
    cost_usd: float
    quota: int | None = None


class ViolationType(BaseModel):
    type: str
    count: int


class PlatformAnalytics(BaseModel):
    overview: AnalyticsOverview
    growth: list[GrowthPoint]
    plans: list[PlanBreakdown]
    top_workspaces: list[WorkspaceUsage]
    violations_by_type: list[ViolationType]
