from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

PolicyType = Literal[
    "no_pii", "max_tool_calls", "cost_guard", "deny_list", "allow_list", "llm_judge"
]
Severity = Literal["low", "medium", "high", "critical"]


class PolicyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    type: PolicyType
    agent_id: str | None = None
    enabled: bool = True
    severity: Severity = "high"
    config: dict[str, Any] = Field(default_factory=dict)


class PolicyUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    enabled: bool | None = None
    severity: Severity | None = None
    config: dict[str, Any] | None = None


class PolicyRead(BaseModel):
    id: str
    user_id: str
    agent_id: str | None
    name: str
    type: str
    enabled: bool
    severity: str
    config: dict[str, Any]
    created_at: datetime

    model_config = {"from_attributes": True}


class PolicyTestRequest(BaseModel):
    """Test one or more policies against an arbitrary run payload."""

    input: dict[str, Any] = Field(default_factory=dict)
    output: dict[str, Any] = Field(default_factory=dict)
    tools_used: list[Any] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    policy_ids: list[str] | None = None


class VerdictRead(BaseModel):
    policy_id: str
    policy_type: str
    passed: bool
    severity: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class PolicyTestResponse(BaseModel):
    passed: bool
    violation_count: int
    verdicts: list[VerdictRead]
