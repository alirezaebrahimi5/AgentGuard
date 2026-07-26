from __future__ import annotations

from datetime import datetime
from functools import partial
from typing import Any

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel

from app.models.base import new_id, utc_timestamp, utcnow


class Run(SQLModel, table=True):
    __tablename__ = "runs"

    id: str = Field(default_factory=partial(new_id, "run"), primary_key=True)
    user_id: str = Field(index=True, foreign_key="users.id")
    agent_id: str = Field(index=True, foreign_key="agents.id")

    status: str = Field(default="completed", index=True)  # completed | error | blocked
    input: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    output: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    tools_used: list[Any] = Field(default_factory=list, sa_column=Column(JSON))
    run_metadata: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))

    # Denormalized policy verdict for fast filtering in the runs explorer.
    policy_passed: bool = Field(default=True, index=True)
    violation_count: int = Field(default=0)

    model: str | None = Field(default=None)
    latency_ms: int | None = Field(default=None)
    prompt_tokens: int | None = Field(default=None)
    completion_tokens: int | None = Field(default=None)
    estimated_cost_usd: float | None = Field(default=None)

    replayed_from: str | None = Field(default=None, index=True)
    created_at: datetime = Field(default_factory=utcnow, index=True, sa_type=utc_timestamp())
