from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class AgentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    framework: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=2000)


class AgentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    framework: str | None = Field(default=None, max_length=100)
    description: str | None = Field(default=None, max_length=2000)


class AgentRead(BaseModel):
    id: str
    user_id: str
    name: str
    framework: str | None
    description: str | None
    created_at: datetime

    model_config = {"from_attributes": True}
