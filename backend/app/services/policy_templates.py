"""Pre-built policy templates grouped by category."""

from __future__ import annotations

from typing import Any

TEMPLATES: list[dict[str, Any]] = [
    {
        "id": "sec-no-secrets",
        "category": "Security",
        "name": "Block secrets & credentials",
        "type": "deny_list",
        "severity": "critical",
        "description": "Blocks common secret/credential keywords in agent I/O.",
        "config": {"keywords": ["api_key", "secret", "password", "private_key", "bearer "]},
    },
    {
        "id": "sec-allowlist-tools",
        "category": "Security",
        "name": "Restrict to approved tools",
        "type": "allow_list",
        "severity": "high",
        "description": "Only allow a vetted set of tools to be invoked.",
        "config": {"tools": ["web_search", "calculator", "retriever"]},
    },
    {
        "id": "priv-no-pii",
        "category": "Privacy / GDPR",
        "name": "Block PII (email, phone, SSN, cards)",
        "type": "no_pii",
        "severity": "critical",
        "description": "Detects and blocks personal data leaking in inputs/outputs.",
        "config": {"keywords": []},
    },
    {
        "id": "priv-health-terms",
        "category": "Privacy / GDPR",
        "name": "Block sensitive health terms",
        "type": "deny_list",
        "severity": "high",
        "description": "Flags sensitive health-related terminology (HIPAA-adjacent).",
        "config": {"keywords": ["diagnosis", "prescription", "medical record"]},
    },
    {
        "id": "cost-token-budget",
        "category": "Cost Control",
        "name": "Token budget per run",
        "type": "cost_guard",
        "severity": "medium",
        "description": "Caps estimated token usage per run.",
        "config": {"max_tokens": 8000},
    },
    {
        "id": "cost-usd-budget",
        "category": "Cost Control",
        "name": "USD budget per run",
        "type": "cost_guard",
        "severity": "high",
        "description": "Caps estimated USD cost per run.",
        "config": {"max_usd": 0.50},
    },
    {
        "id": "comp-tool-cap",
        "category": "Compliance",
        "name": "Limit tool calls (loop guard)",
        "type": "max_tool_calls",
        "severity": "medium",
        "description": "Prevents runaway agents by capping tool invocations.",
        "config": {"max": 15},
    },
]


def by_id(template_id: str) -> dict[str, Any] | None:
    return next((t for t in TEMPLATES if t["id"] == template_id), None)
