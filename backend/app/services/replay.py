"""Replay a recorded run.

Two modes:

* **Deterministic** (default) — apply shallow ``modifications`` to the recorded input,
  persist a linked run, re-evaluate policies, and diff. The output is not regenerated, so
  the replayed content is reproducible. Use it to answer "would today's policies have
  caught this?". Note that re-evaluation includes ``llm_judge`` policies, which do call
  the model — deliberately, since a policy backtest that silently skipped the AI rules
  would answer the wrong question. Repeats hit the verdict cache.
* **Regenerated** (``regenerate=true``) — additionally re-execute the task on the target
  model and record the real output, tokens, latency, and cost. Use it to answer "does a
  cheaper model still behave?". Non-deterministic and billable by definition.
"""

from __future__ import annotations

import json
from typing import Any

from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai import pricing as ai_pricing
from app.ai.base import wrap_untrusted
from app.ai.errors import LLMError
from app.ai.prompts import REPLAY_SYSTEM
from app.ai.provider import get_provider
from app.config import get_settings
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


def _prompt_from_input(payload: dict[str, Any]) -> str:
    """Recover the task text from a recorded input payload.

    The SDK records whatever the caller passed, so there is no guaranteed prompt field.
    Check the conventional keys, then fall back to the whole payload as JSON.
    """
    for key in ("prompt", "task", "query", "question", "input", "message", "text"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return json.dumps(payload, ensure_ascii=False, default=str)


async def _regenerate_output(
    *, payload: dict[str, Any], model: str | None
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Re-execute the recorded task and return ``(output, run_metadata)``."""
    provider = get_provider()
    if provider is None:
        raise HTTPException(
            503,
            "Replay regeneration needs an LLM provider. Set AGENTGUARD_LLM_PROVIDER "
            "and GOOGLE_API_KEY, or replay without regenerate.",
        )

    if model and not provider.supports_model(model):
        raise HTTPException(
            400,
            f"Provider '{provider.name}' cannot serve model '{model}'. "
            f"Omit new_model to regenerate on '{provider.model}'.",
        )

    settings = get_settings()
    prompt = _prompt_from_input(payload)
    try:
        response = await provider.generate_text(
            system=REPLAY_SYSTEM,
            user=wrap_untrusted(prompt, max_chars=settings.llm_max_input_chars),
            max_output_tokens=settings.llm_replay_max_output_tokens,
            model=model,
        )
    except LLMError as exc:
        raise HTTPException(exc.status_code, f"Replay regeneration failed: {exc.message}") from exc

    meta = {
        "regenerated": True,
        "replay_provider": provider.name,
        "replay_model": response.model,
        "requested_model": model or response.model,
        "prompt_tokens": response.prompt_tokens,
        "completion_tokens": response.completion_tokens,
        "cost_usd": response.cost_usd,
        "latency_ms": response.latency_ms,
    }
    return {"text": response.text, "answer": response.text}, meta


async def replay_run(
    session: AsyncSession,
    user_id: str,
    *,
    run_id: str,
    new_model: str | None,
    modifications: dict[str, Any],
    regenerate: bool = False,
) -> tuple[Run, Run, list[FieldDiff], list[Verdict], dict[str, Any]]:
    original = await runs_service.get_run(session, user_id, run_id)
    new_input = {**original.input, **(modifications or {})}

    output = original.output
    model = new_model or original.model
    latency_ms = original.latency_ms
    prompt_tokens = None
    completion_tokens = None
    cost = None
    llm_meta: dict[str, Any] = {"regenerated": False}

    if regenerate:
        output, llm_meta = await _regenerate_output(payload=new_input, model=new_model)
        model = llm_meta["replay_model"]
        latency_ms = llm_meta["latency_ms"]
        prompt_tokens = llm_meta["prompt_tokens"]
        completion_tokens = llm_meta["completion_tokens"]
        cost = ai_pricing.cost_usd(model, prompt_tokens, completion_tokens)

    record = RunRecord(
        agent_id=original.agent_id,
        status=original.status if original.status != "blocked" else "completed",
        input=new_input,
        output=output,
        tools_used=original.tools_used,
        metadata={**original.run_metadata, "replay": True, **llm_meta},
        model=model,
        latency_ms=latency_ms,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        estimated_cost_usd=cost,
        replayed_from=original.id,
    )

    replayed, verdicts = await runs_service.record_run(session, user_id, record)
    diffs = _diff(original, replayed)
    return original, replayed, diffs, verdicts, llm_meta
