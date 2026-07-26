from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from app.schemas.policy import VerdictRead


class RunRecord(BaseModel):
    """Payload the SDK posts to record an execution."""

    agent_id: str | None = None
    agent_name: str | None = Field(
        default=None,
        description="If agent_id is omitted, an agent with this name is found/created.",
    )
    status: str = "completed"
    input: dict[str, Any] = Field(default_factory=dict)
    output: dict[str, Any] = Field(default_factory=dict)
    tools_used: list[Any] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    model: str | None = None
    latency_ms: int | None = None
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    estimated_cost_usd: float | None = None
    replayed_from: str | None = None


class RunRead(BaseModel):
    id: str
    user_id: str
    agent_id: str
    status: str
    input: dict[str, Any]
    output: dict[str, Any]
    tools_used: list[Any]
    run_metadata: dict[str, Any] = Field(serialization_alias="metadata")
    policy_passed: bool
    violation_count: int
    model: str | None
    latency_ms: int | None
    prompt_tokens: int | None
    completion_tokens: int | None
    estimated_cost_usd: float | None
    replayed_from: str | None
    created_at: datetime

    model_config = {"from_attributes": True, "populate_by_name": True}


class RunRecordResponse(BaseModel):
    run: RunRead
    policy_passed: bool
    violation_count: int
    verdicts: list[VerdictRead]


class ReplayRequest(BaseModel):
    run_id: str
    new_model: str | None = None
    modifications: dict[str, Any] = Field(
        default_factory=dict,
        description="Shallow overrides applied to the recorded input before re-evaluation.",
    )
    regenerate: bool = Field(
        default=False,
        description=(
            "Re-execute the task on the target model instead of reusing the recorded "
            "output. Requires a configured LLM provider; billable and non-deterministic."
        ),
    )


class FieldDiff(BaseModel):
    field: str
    original: Any = None
    replayed: Any = None


class ReplayResponse(BaseModel):
    original: RunRead
    replayed: RunRead
    diffs: list[FieldDiff]
    verdicts: list[VerdictRead]
    regenerated: bool = False
    llm: dict[str, Any] = Field(
        default_factory=dict,
        description="Provider, model, tokens, latency, and cost when regenerated.",
    )
