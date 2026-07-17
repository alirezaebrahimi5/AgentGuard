from __future__ import annotations

from typing import Any


class AgentGuardError(Exception):
    """Base class for all AgentGuard SDK errors."""


class PolicyViolation(AgentGuardError):
    """Raised when an enforced policy blocks a run.

    Attributes:
        violations: list of failed verdict dicts (policy_type, message, severity, details).
    """

    def __init__(self, violations: list[dict[str, Any]]):
        self.violations = violations
        summary = "; ".join(f"{v.get('policy_type')}: {v.get('message')}" for v in violations)
        super().__init__(f"Policy violation(s): {summary}")
