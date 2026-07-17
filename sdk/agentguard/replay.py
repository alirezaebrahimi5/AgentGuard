"""Replay helper — thin wrapper over the backend replay endpoint."""

from __future__ import annotations

from typing import Any

from agentguard.client import AgentGuardClient, get_client


def replay(
    run_id: str,
    new_model: str | None = None,
    modifications: dict[str, Any] | None = None,
    *,
    client: AgentGuardClient | None = None,
) -> dict[str, Any]:
    """Re-run a recorded execution against optional new model / input overrides.

    Returns the backend's replay response: ``{original, replayed, diffs, verdicts}``.
    """
    return (client or get_client()).replay(run_id, new_model=new_model, modifications=modifications)
