"""Async policy evaluation for LLM-backed rules.

Deterministic policies stay in :mod:`app.services.policy_engine`; this module adds the
`llm_judge` type and exposes :func:`evaluate_all`, the single entry point callers on an
event loop should use.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

from app.ai.judge import DEFAULT_RULE, judge_run
from app.services.policy_engine import (
    ASYNC_POLICY_TYPES,
    PolicySpec,
    RunData,
    Verdict,
    evaluate,
)

# Judge calls for one run go out together; a run with four LLM policies should cost one
# round trip of latency, not four.
_MAX_CONCURRENT_JUDGE_CALLS = 4


def _render(value: Any) -> str:
    if isinstance(value, str):
        return value
    try:
        return json.dumps(value, ensure_ascii=False, default=str)
    except (TypeError, ValueError):
        return str(value)


def judge_content(run: RunData, config: dict[str, Any]) -> str:
    """Build the text shown to the judge.

    ``scope`` lets a policy look at only what it cares about — an output-toxicity rule
    should not be tripped by a hostile user prompt the agent correctly refused.
    """
    scope = str(config.get("scope", "both")).lower()
    parts: list[str] = []
    if scope in ("input", "both"):
        parts.append(f"INPUT:\n{_render(run.input)}")
    if scope in ("output", "both"):
        parts.append(f"OUTPUT:\n{_render(run.output)}")
    if config.get("include_tools", True) and run.tools_used:
        parts.append(f"TOOL CALLS:\n{_render(run.tools_used)}")
    return "\n\n".join(parts)


async def _judge_policy(run: RunData, policy: PolicySpec) -> Verdict:
    config = policy.config or {}
    outcome = await judge_run(
        rule=str(config.get("rule") or config.get("prompt") or DEFAULT_RULE),
        content=judge_content(run, config),
        tools=", ".join(run.tool_names()),
        model=str(run.metadata.get("model") or ""),
        config=config,
    )
    return Verdict(
        policy_id=policy.id,
        policy_type=policy.type,
        passed=outcome.passed,
        severity=policy.severity,
        message=outcome.message,
        details=outcome.details,
    )


async def evaluate_llm_policies(run: RunData, policies: list[PolicySpec]) -> list[Verdict]:
    """Evaluate only the LLM-backed policies, concurrently."""
    targets = [p for p in policies if p.enabled and p.type in ASYNC_POLICY_TYPES]
    if not targets:
        return []

    semaphore = asyncio.Semaphore(_MAX_CONCURRENT_JUDGE_CALLS)

    async def _guarded(policy: PolicySpec) -> Verdict:
        async with semaphore:
            return await _judge_policy(run, policy)

    return list(await asyncio.gather(*(_guarded(p) for p in targets)))


async def evaluate_all(run: RunData, policies: list[PolicySpec]) -> list[Verdict]:
    """Deterministic verdicts first, then LLM verdicts, in one list."""
    verdicts = evaluate(run, policies)
    verdicts.extend(await evaluate_llm_policies(run, policies))
    return verdicts
