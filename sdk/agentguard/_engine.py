"""Local, dependency-free policy evaluation.

Mirrors the server-side engine so policies can be enforced *before* data ever
leaves the process. Kept intentionally small; the backend remains the canonical
evaluator for recorded runs.
"""

from __future__ import annotations

import re
from typing import Any

_PII_PATTERNS = {
    "email": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    "phone": re.compile(r"\b(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)\d{3}[\s.-]?\d{4}\b"),
    "ssn": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "credit_card": re.compile(r"\b(?:\d[ -]?){13,16}\b"),
}

# Blended USD per 1K tokens, assuming a 3:1 input/output mix. Mirrors
# backend/app/ai/pricing.py; update both together.
_PRICE_PER_1K = {
    "gemini-3.1-flash-lite": 0.000175,
    "gemini-3.1-flash": 0.000850,
    "gemini-3.1-pro": 0.003438,
    "gemini-2.0-flash": 0.000175,
    "gemini-1.5-flash": 0.000131,
    "gemini-1.5-pro": 0.002188,
    "gpt-4o-mini": 0.000263,
    "gpt-4o": 0.004375,
    "gpt-4-turbo": 0.015,
    "gpt-4": 0.0375,
    "gpt-3.5-turbo": 0.000750,
    "claude-3-5-haiku": 0.001600,
    "claude-3-5-sonnet": 0.006,
    "claude-3-haiku": 0.000500,
    "claude-3-opus": 0.030,
    "default": 0.003,
}


def stringify(value: Any) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        return " ".join(stringify(v) for v in value.values())
    if isinstance(value, (list, tuple)):
        return " ".join(stringify(v) for v in value)
    return str(value)


def estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4) if text else 0


def estimate_cost_usd(tokens: int, model: str | None) -> float:
    name = (model or "").lower()
    matches = [k for k in _PRICE_PER_1K if k != "default" and name.startswith(k)]
    price = _PRICE_PER_1K[max(matches, key=len)] if matches else _PRICE_PER_1K["default"]
    return round(tokens / 1000 * price, 6)


def _tool_names(tools: list[Any]) -> list[str]:
    names = []
    for t in tools:
        if isinstance(t, str):
            names.append(t)
        elif isinstance(t, dict):
            names.append(str(t.get("name") or t.get("tool") or ""))
        else:
            names.append(str(t))
    return [n for n in names if n]


def evaluate_one(policy_type: str, config: dict[str, Any], run: dict[str, Any]) -> dict[str, Any]:
    text = f"{stringify(run.get('input'))}\n{stringify(run.get('output'))}"
    tools = run.get("tools_used") or []

    if policy_type == "no_pii":
        found = {k: p.findall(text) for k, p in _PII_PATTERNS.items()}
        found = {k: v for k, v in found.items() if v}
        keywords = [k for k in config.get("keywords", []) if k.lower() in text.lower()]
        passed = not found and not keywords
        return _v(passed, "PII detected" if not passed else "No PII detected.",
                  {"pii": list(found), "keywords": keywords})

    if policy_type == "max_tool_calls":
        limit = int(config.get("max", config.get("max_calls", 10)))
        count = len(tools)
        return _v(count <= limit, f"{count}/{limit} tool calls", {"count": count, "limit": limit})

    if policy_type == "cost_guard":
        # Blended-rate approximation. The backend re-checks with split input/output
        # pricing on record, and its verdict is the one that counts.
        tokens = (run.get("prompt_tokens") or 0) + (run.get("completion_tokens") or 0)
        if tokens == 0:
            tokens = estimate_tokens(text)
        model = run.get("model") or config.get("model")
        cost = run.get("estimated_cost_usd")
        if cost is None:
            cost = estimate_cost_usd(tokens, model)
        max_tokens = config.get("max_tokens")
        max_cost = config.get("max_usd", config.get("max_cost_usd"))
        if max_tokens is not None and tokens > int(max_tokens):
            return _v(False, f"Token budget exceeded: {tokens} > {max_tokens}",
                      {"tokens": tokens, "cost_usd": cost})
        if max_cost is not None and cost > float(max_cost):
            return _v(False, f"Cost budget exceeded: ${cost:.4f}", {"tokens": tokens, "cost_usd": cost})
        return _v(True, f"~{tokens} tokens (~${cost:.4f})", {"tokens": tokens, "cost_usd": cost})

    if policy_type == "deny_list":
        keywords = [k for k in config.get("keywords", config.get("terms", [])) if k.lower() in text.lower()]
        return _v(not keywords, "Denied terms present" if keywords else "OK", {"terms": keywords})

    if policy_type == "allow_list":
        allowed = {t.lower() for t in config.get("tools", config.get("allowed", []))}
        if not allowed:
            return _v(True, "Allow-list empty", {})
        disallowed = [t for t in _tool_names(tools) if t.lower() not in allowed]
        return _v(not disallowed, "Disallowed tools used" if disallowed else "OK",
                  {"disallowed": disallowed})

    if policy_type == "llm_judge":
        # Judged server-side: the provider key stays on the backend, and an inline
        # model call would add seconds of latency to every wrapped agent invocation.
        return _v(True, "Evaluated server-side on record.", {"deferred": True})

    return _v(True, "Unknown policy type; skipped.", {})


def _v(passed: bool, message: str, details: dict[str, Any]) -> dict[str, Any]:
    return {"passed": passed, "message": message, "details": details}
