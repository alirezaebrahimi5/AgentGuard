from __future__ import annotations

from datetime import datetime, timedelta
from functools import partial

from sqlmodel import Field, SQLModel

from app.models.base import new_id, utc_timestamp, utcnow

ROLES = ("admin", "developer", "auditor", "viewer")
INVITE_TTL_DAYS = 7


class Workspace(SQLModel, table=True):
    __tablename__ = "workspaces"

    id: str = Field(default_factory=partial(new_id, "ws"), primary_key=True)
    owner_user_id: str = Field(index=True, foreign_key="users.id")
    name: str
    plan: str = Field(default="free")  # free | pro | enterprise
    audit_retention_days: int = Field(default=90)
    # enforce = block violating runs; monitor = log violations but allow run through
    policy_mode: str = Field(default="enforce")
    created_at: datetime = Field(default_factory=utcnow, sa_type=utc_timestamp())


class Membership(SQLModel, table=True):
    __tablename__ = "memberships"

    id: str = Field(default_factory=partial(new_id, "mem"), primary_key=True)
    workspace_id: str = Field(index=True, foreign_key="workspaces.id")
    user_id: str = Field(index=True, foreign_key="users.id")
    role: str = Field(default="admin")  # one of ROLES
    created_at: datetime = Field(default_factory=utcnow, sa_type=utc_timestamp())


class RunComment(SQLModel, table=True):
    __tablename__ = "run_comments"

    id: str = Field(default_factory=partial(new_id, "cmt"), primary_key=True)
    run_id: str = Field(index=True, foreign_key="runs.id")
    user_id: str = Field(index=True, foreign_key="users.id")
    author_email: str
    body: str
    created_at: datetime = Field(default_factory=utcnow, index=True, sa_type=utc_timestamp())


class WorkspaceInvite(SQLModel, table=True):
    __tablename__ = "workspace_invites"

    id: str = Field(default_factory=partial(new_id, "inv"), primary_key=True)
    workspace_id: str = Field(index=True, foreign_key="workspaces.id")
    email: str = Field(index=True)
    role: str = Field(default="developer")
    token: str = Field(index=True)
    status: str = Field(default="pending")  # pending | accepted | revoked
    invited_by: str = ""
    created_at: datetime = Field(default_factory=utcnow, sa_type=utc_timestamp())
    expires_at: datetime = Field(
        default_factory=lambda: utcnow() + timedelta(days=INVITE_TTL_DAYS),
        sa_type=utc_timestamp(),
    )
