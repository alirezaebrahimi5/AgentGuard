from __future__ import annotations

from datetime import datetime
from functools import partial

from sqlmodel import Field, SQLModel

from app.models.base import new_id, utc_timestamp, utcnow


class Agent(SQLModel, table=True):
    __tablename__ = "agents"

    id: str = Field(default_factory=partial(new_id, "agt"), primary_key=True)
    user_id: str = Field(index=True, foreign_key="users.id")
    name: str = Field(index=True)
    framework: str | None = Field(default=None, description="langchain | crewai | custom ...")
    description: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=utcnow, sa_type=utc_timestamp())
