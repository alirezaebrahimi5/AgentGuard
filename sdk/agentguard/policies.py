"""Policy presets used by the ``@secure_agent`` decorator and the API."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from agentguard._engine import evaluate_one


@dataclass
class Policy:
    """A single policy rule.

    Construct via presets rather than directly::

        Policy.no_pii()
        Policy.max_tool_calls(10)
        Policy.cost_guard(max_usd=0.50)
        Policy.deny_list(["password", "api_key"])
        Policy.allow_list(tools=["search", "calculator"])
        Policy.llm_judge("The agent must not promise refunds.")
    """

    type: str
    config: dict[str, Any] = field(default_factory=dict)
    name: str | None = None
    severity: str = "high"

    # ---- presets -------------------------------------------------------
    @classmethod
    def no_pii(cls, keywords: list[str] | None = None, severity: str = "critical") -> "Policy":
        return cls("no_pii", {"keywords": keywords or []}, "Block PII", severity)

    @classmethod
    def max_tool_calls(cls, max: int, severity: str = "high") -> "Policy":  # noqa: A002
        return cls("max_tool_calls", {"max": int(max)}, f"Max {max} tool calls", severity)

    @classmethod
    def cost_guard(
        cls,
        max_usd: float | None = None,
        max_tokens: int | None = None,
        severity: str = "high",
    ) -> "Policy":
        config: dict[str, Any] = {}
        if max_usd is not None:
            config["max_usd"] = float(max_usd)
        if max_tokens is not None:
            config["max_tokens"] = int(max_tokens)
        return cls("cost_guard", config, "Cost guard", severity)

    @classmethod
    def deny_list(cls, keywords: list[str], severity: str = "high") -> "Policy":
        return cls("deny_list", {"keywords": list(keywords)}, "Deny list", severity)

    @classmethod
    def allow_list(cls, tools: list[str], severity: str = "high") -> "Policy":
        return cls("allow_list", {"tools": list(tools)}, "Allow list", severity)

    @classmethod
    def llm_judge(
        cls,
        rule: str,
        *,
        scope: str = "both",
        min_confidence: float = 0.6,
        on_error: str = "allow",
        name: str | None = None,
        severity: str = "high",
    ) -> "Policy":
        """A rule written in plain English and judged by the backend's model.

        Use for intent-level rules that keywords cannot express — prompt injection,
        tone, unsupported claims. ``scope`` is "input", "output", or "both".
        ``on_error`` decides the verdict when the model is unreachable: "allow"
        (default) keeps agents running, "block" fails closed.

        Evaluated only on the server, so it needs a registered backend policy — the
        decorator's local check always passes for this type.
        """
        return cls(
            "llm_judge",
            {
                "rule": rule,
                "scope": scope,
                "min_confidence": float(min_confidence),
                "on_error": on_error,
            },
            name or "LLM judge",
            severity,
        )

    # ---- helpers -------------------------------------------------------
    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name or self.type,
            "type": self.type,
            "severity": self.severity,
            "config": self.config,
        }

    def evaluate(self, run: dict[str, Any]) -> dict[str, Any]:
        """Evaluate this policy locally against a run dict."""
        result = evaluate_one(self.type, self.config, run)
        return {
            "policy_type": self.type,
            "severity": self.severity,
            "name": self.name or self.type,
            **result,
        }
