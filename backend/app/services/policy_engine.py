"""Pure policy evaluation engine.

Stateless and DB-free so it can be unit-tested in isolation and reused by the
replay path. Each evaluator takes a normalized :class:`RunData` plus a policy's
``config`` dict and returns an :class:`EvalResult`.

Supported policy types:
- ``no_pii``        block emails/phones/SSNs/credit-cards + custom keywords
- ``max_tool_calls`` cap the number of tool invocations
- ``cost_guard``    cap estimated tokens and/or USD cost
- ``deny_list``     block if any denied keyword appears
- ``allow_list``    block if a tool outside the allowed set is used

``llm_judge`` is evaluated separately in :mod:`app.services.policy_ai` because it needs
I/O; :func:`evaluate` skips it so this module stays synchronous and pure.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from app.ai.pricing import blended_cost_usd
from app.ai.pricing import cost_usd as split_cost_usd

# ---------------------------------------------------------------------------
# Normalized input
# ---------------------------------------------------------------------------


@dataclass
class RunData:
    """Everything the engine needs to evaluate a run."""

    input: dict[str, Any] = field(default_factory=dict)
    output: dict[str, Any] = field(default_factory=dict)
    tools_used: list[Any] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    estimated_cost_usd: float | None = None

    def text_blob(self) -> str:
        """Flatten input + output into a single searchable string."""
        return f"{_stringify(self.input)}\n{_stringify(self.output)}"

    def tool_names(self) -> list[str]:
        names: list[str] = []
        for t in self.tools_used:
            if isinstance(t, str):
                names.append(t)
            elif isinstance(t, dict):
                names.append(str(t.get("name") or t.get("tool") or ""))
            else:
                names.append(str(t))
        return [n for n in names if n]


@dataclass
class EvalResult:
    passed: bool
    message: str = ""
    details: dict[str, Any] = field(default_factory=dict)


def _stringify(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return " ".join(_stringify(v) for v in value.values())
    if isinstance(value, (list, tuple)):
        return " ".join(_stringify(v) for v in value)
    return str(value)


# ---------------------------------------------------------------------------
# Token / cost estimation
# ---------------------------------------------------------------------------


def estimate_tokens(text: str) -> int:
    """Fallback token count (~4 chars/token) for runs recorded without usage data."""
    if not text:
        return 0
    return max(1, len(text) // 4)


def estimate_cost_usd(tokens: int, model: str | None) -> float:
    """Cost from a total token count; see :mod:`app.ai.pricing` for the rate table."""
    return blended_cost_usd(tokens, model)


# ---------------------------------------------------------------------------
# PII detection
# ---------------------------------------------------------------------------

_PII_PATTERNS: dict[str, re.Pattern[str]] = {
    "email": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    "phone": re.compile(r"\b(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)\d{3}[\s.-]?\d{4}\b"),
    "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "credit_card": re.compile(r"\b(?:\d[ -]?){13,16}\b"),
}


def detect_pii(text: str) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for label, pattern in _PII_PATTERNS.items():
        matches = pattern.findall(text)
        if matches:
            found[label] = list({_redact(m if isinstance(m, str) else m[0]) for m in matches})
    return found


def _redact(value: str) -> str:
    value = value.strip()
    if len(value) <= 4:
        return "*" * len(value)
    return value[:2] + "*" * (len(value) - 4) + value[-2:]


# ---------------------------------------------------------------------------
# Evaluators
# ---------------------------------------------------------------------------


def eval_no_pii(run: RunData, config: dict[str, Any]) -> EvalResult:
    text = run.text_blob()
    found = detect_pii(text)

    keywords = [k.lower() for k in config.get("keywords", [])]
    hit_keywords = [k for k in keywords if k in text.lower()]

    if not found and not hit_keywords:
        return EvalResult(True, "No PII detected.")
    kinds = list(found.keys()) + (["keyword"] if hit_keywords else [])
    return EvalResult(
        False,
        f"Potential PII detected: {', '.join(kinds)}.",
        {"pii": found, "keywords": hit_keywords},
    )


def eval_max_tool_calls(run: RunData, config: dict[str, Any]) -> EvalResult:
    limit = int(config.get("max", config.get("max_calls", 10)))
    count = len(run.tools_used)
    if count <= limit:
        return EvalResult(True, f"{count}/{limit} tool calls.")
    return EvalResult(
        False,
        f"Tool-call limit exceeded: {count} > {limit}.",
        {"count": count, "limit": limit, "tools": run.tool_names()},
    )


def eval_cost_guard(run: RunData, config: dict[str, Any]) -> EvalResult:
    model = str(run.metadata.get("model") or config.get("model") or "")
    tokens = (run.prompt_tokens or 0) + (run.completion_tokens or 0)
    cost = run.estimated_cost_usd
    if cost is None and tokens:
        # Must match what gets persisted for this run, or a run can pass the budget
        # check and then be stored above it.
        cost = split_cost_usd(model, run.prompt_tokens, run.completion_tokens)
    elif cost is None:
        tokens = estimate_tokens(run.text_blob())
        cost = estimate_cost_usd(tokens, model)

    max_tokens = config.get("max_tokens")
    max_cost = config.get("max_usd", config.get("max_cost_usd"))

    if max_tokens is not None and tokens > int(max_tokens):
        return EvalResult(
            False,
            f"Token budget exceeded: {tokens} > {max_tokens}.",
            {"tokens": tokens, "max_tokens": int(max_tokens), "cost_usd": cost},
        )
    if max_cost is not None and cost > float(max_cost):
        return EvalResult(
            False,
            f"Cost budget exceeded: ${cost:.4f} > ${float(max_cost):.4f}.",
            {"tokens": tokens, "cost_usd": cost, "max_usd": float(max_cost)},
        )
    return EvalResult(True, f"~{tokens} tokens (~${cost:.4f}).", {"tokens": tokens, "cost_usd": cost})


def eval_deny_list(run: RunData, config: dict[str, Any]) -> EvalResult:
    keywords = [k.lower() for k in config.get("keywords", config.get("terms", []))]
    text = run.text_blob().lower()
    hits = [k for k in keywords if k in text]
    if not hits:
        return EvalResult(True, "No denied terms present.")
    return EvalResult(False, f"Denied terms present: {', '.join(hits)}.", {"terms": hits})


def eval_allow_list(run: RunData, config: dict[str, Any]) -> EvalResult:
    allowed = {t.lower() for t in config.get("tools", config.get("allowed", []))}
    if not allowed:
        return EvalResult(True, "Allow-list empty; nothing enforced.")
    used = run.tool_names()
    disallowed = [t for t in used if t.lower() not in allowed]
    if not disallowed:
        return EvalResult(True, "All tools within allow-list.")
    return EvalResult(
        False,
        f"Disallowed tools used: {', '.join(disallowed)}.",
        {"disallowed": disallowed, "allowed": sorted(allowed)},
    )


EVALUATORS = {
    "no_pii": eval_no_pii,
    "max_tool_calls": eval_max_tool_calls,
    "cost_guard": eval_cost_guard,
    "deny_list": eval_deny_list,
    "allow_list": eval_allow_list,
}

# Types that require a network call and are therefore handled by app.services.policy_ai.
ASYNC_POLICY_TYPES = frozenset({"llm_judge"})


@dataclass
class PolicySpec:
    """Minimal policy shape the engine needs (decoupled from the ORM)."""

    id: str
    type: str
    config: dict[str, Any] = field(default_factory=dict)
    severity: str = "high"
    enabled: bool = True


@dataclass
class Verdict:
    policy_id: str
    policy_type: str
    passed: bool
    severity: str
    message: str
    details: dict[str, Any] = field(default_factory=dict)


def evaluate(run: RunData, policies: list[PolicySpec]) -> list[Verdict]:
    """Run every enabled deterministic policy and return per-policy verdicts.

    LLM-backed types are skipped; :func:`app.services.policy_ai.evaluate_all` combines
    both halves for callers that can await.
    """
    verdicts: list[Verdict] = []
    for policy in policies:
        if not policy.enabled or policy.type in ASYNC_POLICY_TYPES:
            continue
        evaluator = EVALUATORS.get(policy.type)
        if evaluator is None:
            verdicts.append(
                Verdict(policy.id, policy.type, True, policy.severity, "Unknown policy type; skipped.")
            )
            continue
        result = evaluator(run, policy.config or {})
        verdicts.append(
            Verdict(
                policy_id=policy.id,
                policy_type=policy.type,
                passed=result.passed,
                severity=policy.severity,
                message=result.message,
                details=result.details,
            )
        )
    return verdicts
