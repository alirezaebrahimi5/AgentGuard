"""Replay helper — thin wrapper over the backend replay endpoint."""

from __future__ import annotations

from typing import Any

from agentguard.client import AgentGuardClient, get_client


def replay(
    run_id: str,
    new_model: str | None = None,
    modifications: dict[str, Any] | None = None,
    *,
    regenerate: bool = False,
    client: AgentGuardClient | None = None,
) -> dict[str, Any]:
    """Re-run a recorded execution against optional new model / input overrides.

    By default this is deterministic: the recorded output is re-evaluated against
    current policies, nothing is generated, and nothing is billed. Pass
    ``regenerate=True`` to have the backend actually re-execute the task on the target
    model and record the real output, tokens, and cost.

    Returns ``{original, replayed, diffs, verdicts, regenerated, llm}``.
    """
    return (client or get_client()).replay(
        run_id, new_model=new_model, modifications=modifications, regenerate=regenerate
    )
