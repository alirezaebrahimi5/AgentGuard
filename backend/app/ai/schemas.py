"""Structured shapes the model must return.

Kept deliberately flat — no nested models, no optional unions. Gemini's
``response_schema`` accepts a subset of JSON Schema, and ``$defs``/``anyOf`` produced
by richer Pydantic models are rejected at request time.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class JudgeVerdict(BaseModel):
    """A single policy decision made by the model."""

    verdict: Literal["pass", "violation"]
    confidence: float = Field(ge=0.0, le=1.0)
    reason: str = Field(max_length=600)
    categories: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)

    @field_validator("categories", "evidence", mode="before")
    @classmethod
    def _coerce_list(cls, value: Any) -> Any:
        if value is None:
            return []
        if isinstance(value, str):
            return [value]
        return value

    @field_validator("evidence")
    @classmethod
    def _trim_evidence(cls, value: list[str]) -> list[str]:
        # Evidence is quoted attacker-controlled text stored in the audit trail;
        # cap it so a hostile run cannot bloat the verdict row.
        return [item[:200] for item in value[:5]]

    @property
    def passed(self) -> bool:
        return self.verdict == "pass"


def judge_schema() -> dict[str, Any]:
    return {
        "type": "object",
        "properties": {
            "verdict": {"type": "string", "enum": ["pass", "violation"]},
            "confidence": {"type": "number"},
            "reason": {"type": "string"},
            "categories": {"type": "array", "items": {"type": "string"}},
            "evidence": {"type": "array", "items": {"type": "string"}},
        },
        "required": ["verdict", "confidence", "reason"],
    }
