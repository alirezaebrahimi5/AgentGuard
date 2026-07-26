"""Request-scoped LLM usage accounting.

A single recorded run can trigger several judge calls plus a replay completion. Ops
needs the per-request total, so counters live in a ContextVar rather than module
globals — concurrent requests on the same worker must not pool their token counts.
"""

from __future__ import annotations

from contextvars import ContextVar
from dataclasses import dataclass, replace


@dataclass(frozen=True)
class UsageSnapshot:
    calls: int = 0
    cache_hits: int = 0
    errors: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0

    @property
    def total_tokens(self) -> int:
        return self.prompt_tokens + self.completion_tokens


_usage: ContextVar[UsageSnapshot] = ContextVar("agentguard_llm_usage", default=UsageSnapshot())


def reset_usage() -> None:
    _usage.set(UsageSnapshot())


def record_call(
    *, prompt_tokens: int = 0, completion_tokens: int = 0, cost_usd: float = 0.0
) -> None:
    current = _usage.get()
    _usage.set(
        replace(
            current,
            calls=current.calls + 1,
            prompt_tokens=current.prompt_tokens + prompt_tokens,
            completion_tokens=current.completion_tokens + completion_tokens,
            cost_usd=round(current.cost_usd + cost_usd, 6),
        )
    )


def record_cache_hit() -> None:
    current = _usage.get()
    _usage.set(replace(current, cache_hits=current.cache_hits + 1))


def record_error() -> None:
    current = _usage.get()
    _usage.set(replace(current, errors=current.errors + 1))


def get_usage() -> UsageSnapshot:
    return _usage.get()
