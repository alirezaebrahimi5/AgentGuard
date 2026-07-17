"""Replay a recorded run.

MVP semantics: replay is *deterministic over recorded data*. We take the original
run, apply shallow ``modifications`` to its input and/or a ``new_model``, persist a
new run (linked via ``replayed_from``), re-evaluate policies, and diff the two.

Live LLM re-execution is intentionally out of scope for the MVP (provider keys,
non-determinism). A provider adapter can slot in here later to regenerate output.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Run
from app.schemas.run import FieldDiff, RunRecord
from app.services import runs as runs_service
from app.services.policy_engine import Verdict


def _diff(original: Run, replayed: Run) -> list[FieldDiff]:
    fields = ["input", "output", "tools_used", "model", "estimated_cost_usd", "policy_passed"]
    diffs: list[FieldDiff] = []
    for field in fields:
        o = getattr(original, field)
        r = getattr(replayed, field)
        if o != r:
            diffs.append(FieldDiff(field=field, original=o, replayed=r))
    return diffs


async def replay_run(
    session: AsyncSession,
    user_id: str,
    *,
    run_id: str,
    new_model: str | None,
    modifications: dict[str, Any],
) -> tuple[Run, Run, list[FieldDiff], list[Verdict]]:
    original = await runs_service.get_run(session, user_id, run_id)

    new_input = {**original.input, **(modifications or {})}
    record = RunRecord(
        agent_id=original.agent_id,
        status=original.status if original.status != "blocked" else "completed",
        input=new_input,
        output=original.output,
        tools_used=original.tools_used,
        metadata={**original.run_metadata, "replay": True},
        model=new_model or original.model,
        latency_ms=original.latency_ms,
        replayed_from=original.id,
    )

    replayed, verdicts = await runs_service.record_run(session, user_id, record)
    diffs = _diff(original, replayed)
    return original, replayed, diffs, verdicts
