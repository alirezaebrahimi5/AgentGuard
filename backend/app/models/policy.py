from __future__ import annotations

from datetime import datetime
from functools import partial
from typing import Any

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel

from app.models.base import new_id, utc_timestamp, utcnow


class Policy(SQLModel, table=True):
    __tablename__ = "policies"

    id: str = Field(default_factory=partial(new_id, "pol"), primary_key=True)
    user_id: str = Field(index=True, foreign_key="users.id")
    # Optional scoping to a single agent; null = applies to all of the user's agents.
    agent_id: str | None = Field(default=None, index=True, foreign_key="agents.id")

    name: str
    # One of: no_pii | max_tool_calls | cost_guard | deny_list | allow_list
    type: str = Field(index=True)
    enabled: bool = Field(default=True, index=True)
    severity: str = Field(default="high")  # low | medium | high | critical
    # Type-specific config, e.g. {"max": 10} or {"keywords": ["ssn"]}.
    config: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=utcnow, sa_type=utc_timestamp())


class PolicyEvaluation(SQLModel, table=True):
    __tablename__ = "policy_evaluations"

    id: str = Field(default_factory=partial(new_id, "pev"), primary_key=True)
    run_id: str = Field(index=True, foreign_key="runs.id")
    policy_id: str = Field(index=True, foreign_key="policies.id")
    policy_type: str
    passed: bool = Field(index=True)
    severity: str = Field(default="high")
    message: str = ""
    details: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=utcnow, sa_type=utc_timestamp())
