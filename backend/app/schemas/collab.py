from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class CommentCreate(BaseModel):
    body: str = Field(min_length=1, max_length=4000)


class CommentRead(BaseModel):
    id: str
    run_id: str
    author_email: str
    body: str
    created_at: datetime

    model_config = {"from_attributes": True}


class WorkspaceRead(BaseModel):
    id: str
    name: str
    plan: str
    audit_retention_days: int
    policy_mode: str
    created_at: datetime

    model_config = {"from_attributes": True}


class WorkspaceUpdate(BaseModel):
    name: str | None = None
    audit_retention_days: int | None = Field(default=None, ge=7, le=3650)
    policy_mode: str | None = Field(default=None, pattern="^(enforce|monitor)$")


class InviteAccept(BaseModel):
    token: str = Field(min_length=8, max_length=128)


class InviteCreate(BaseModel):
    email: str = Field(min_length=3, max_length=320)
    role: str = Field(default="developer")


class InviteRead(BaseModel):
    id: str
    workspace_id: str
    email: str
    role: str
    status: str
    invited_by: str
    token: str | None = None
    created_at: datetime
    expires_at: datetime

    model_config = {"from_attributes": True}


class MemberRead(BaseModel):
    id: str
    user_id: str
    role: str
    created_at: datetime

    model_config = {"from_attributes": True}


class RoleRead(BaseModel):
    role: str
    description: str
