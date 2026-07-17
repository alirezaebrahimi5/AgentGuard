from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

ChannelType = Literal["slack", "discord", "webhook", "email"]
Severity = Literal["low", "medium", "high", "critical"]


class ChannelCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    type: ChannelType
    target: str = Field(default="", description="Webhook URL or email address")
    enabled: bool = True
    min_severity: Severity = "high"


class ChannelRead(BaseModel):
    id: str
    name: str
    type: str
    target: str
    enabled: bool
    min_severity: str
    created_at: datetime

    model_config = {"from_attributes": True}


class PolicyVersionRead(BaseModel):
    id: str
    policy_id: str
    version: int
    name: str
    type: str
    severity: str
    enabled: bool
    config: dict[str, Any]
    changed_by: str
    created_at: datetime

    model_config = {"from_attributes": True}


class AuditLogRead(BaseModel):
    id: str
    actor_email: str
    action: str
    resource_type: str
    resource_id: str | None
    metadata_json: dict[str, Any] = Field(serialization_alias="metadata")
    created_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


class PolicyTemplate(BaseModel):
    id: str
    category: str
    name: str
    type: str
    severity: str
    description: str
    config: dict[str, Any]


class CreateFromTemplate(BaseModel):
    template_id: str
    agent_id: str | None = None
    name: str | None = None
