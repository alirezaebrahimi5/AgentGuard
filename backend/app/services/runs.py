from __future__ import annotations

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai import pricing as ai_pricing
from app.models import PolicyEvaluation, Run, RunIdempotency, User, Workspace
from app.schemas.run import RunRecord
from app.services import agents as agents_service
from app.services import billing as billing_service
from app.services import notifications as notify_service
from app.services import policies as policies_service
from app.services import workspace as workspace_service
from app.services.policy_ai import evaluate_all
from app.services.policy_engine import (
    RunData,
    Verdict,
    estimate_cost_usd,
    estimate_tokens,
)
from app.metrics import inc


def _run_data(record: RunRecord) -> RunData:
    metadata = dict(record.metadata or {})
    if record.model and "model" not in metadata:
        metadata["model"] = record.model
    return RunData(
        input=record.input,
        output=record.output,
        tools_used=record.tools_used,
        metadata=metadata,
        prompt_tokens=record.prompt_tokens,
        completion_tokens=record.completion_tokens,
        estimated_cost_usd=record.estimated_cost_usd,
    )


def _fill_cost(record: RunRecord, data: RunData) -> tuple[int | None, int | None, float | None]:
    """Prefer real provider usage; fall back to a character-count estimate."""
    prompt = record.prompt_tokens
    completion = record.completion_tokens
    cost = record.estimated_cost_usd
    if cost is None and (prompt or completion):
        cost = ai_pricing.cost_usd(record.model, prompt, completion)
    elif cost is None:
        cost = estimate_cost_usd(estimate_tokens(data.text_blob()), record.model)
    return prompt, completion, cost


async def _check_quota(session: AsyncSession, user_id: str, workspace: Workspace) -> None:
    from app.services import analytics as analytics_service

    stats = await analytics_service.summary(session, user_id)
    quota = billing_service.monthly_quota_for_plan(workspace.plan)
    if quota is not None and stats["total_runs"] >= quota:
        inc("agentguard_runs_quota_exceeded_total")
        raise HTTPException(
            status.HTTP_402_PAYMENT_REQUIRED,
            f"Monthly run quota ({quota}) exceeded for plan '{workspace.plan}'. Upgrade to continue.",
        )


async def get_idempotent_run(
    session: AsyncSession, user_id: str, idempotency_key: str
) -> Run | None:
    result = await session.execute(
        select(RunIdempotency).where(
            RunIdempotency.user_id == user_id,
            RunIdempotency.idempotency_key == idempotency_key,
        )
    )
    row = result.scalar_one_or_none()
    if row is None:
        return None
    return await get_run(session, user_id, row.run_id)


async def record_run(
    session: AsyncSession,
    user_id: str,
    record: RunRecord,
    *,
    idempotency_key: str | None = None,
    workspace: Workspace | None = None,
) -> tuple[Run, list[Verdict]]:
    if idempotency_key:
        existing = await get_idempotent_run(session, user_id, idempotency_key)
        if existing:
            inc("agentguard_runs_idempotent_replay_total")
            evals = await evaluations_for_run(session, existing.id)
            verdicts = [
                Verdict(
                    policy_id=e.policy_id,
                    policy_type=e.policy_type,
                    passed=e.passed,
                    severity=e.severity,
                    message=e.message,
                    details=e.details,
                )
                for e in evals
            ]
            return existing, verdicts

    if workspace is None:
        user = await session.get(User, user_id)
        if user is None:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found.")
        workspace = await workspace_service.get_or_create_personal(session, user)

    await _check_quota(session, user_id, workspace)

    if record.agent_id:
        agent = await agents_service.get_agent(session, user_id, record.agent_id)
    else:
        agent = await agents_service.get_or_create_by_name(
            session, user_id, record.agent_name or "default-agent"
        )

    data = _run_data(record)
    policies = await policies_service.applicable_policies(session, user_id, agent.id)
    specs = [policies_service.to_spec(p) for p in policies]
    verdicts = await evaluate_all(data, specs)
    violations = [v for v in verdicts if not v.passed]

    prompt, completion, cost = _fill_cost(record, data)

    monitor_mode = workspace.policy_mode == "monitor"
    if violations and not monitor_mode:
        run_status = "blocked"
    else:
        run_status = record.status

    run = Run(
        user_id=user_id,
        agent_id=agent.id,
        status=run_status,
        input=record.input,
        output=record.output,
        tools_used=record.tools_used,
        run_metadata={
            **(record.metadata or {}),
            **({"policy_mode": "monitor"} if monitor_mode and violations else {}),
        },
        policy_passed=not violations,
        violation_count=len(violations),
        model=record.model,
        latency_ms=record.latency_ms,
        prompt_tokens=prompt,
        completion_tokens=completion,
        estimated_cost_usd=cost,
        replayed_from=record.replayed_from,
    )
    session.add(run)
    await session.flush()

    for verdict in verdicts:
        session.add(
            PolicyEvaluation(
                run_id=run.id,
                policy_id=verdict.policy_id,
                policy_type=verdict.policy_type,
                passed=verdict.passed,
                severity=verdict.severity,
                message=verdict.message,
                details=verdict.details,
            )
        )

    if idempotency_key:
        session.add(
            RunIdempotency(
                user_id=user_id,
                idempotency_key=idempotency_key,
                run_id=run.id,
            )
        )

    await session.commit()
    await session.refresh(run)

    inc("agentguard_runs_recorded_total")
    if violations:
        inc("agentguard_runs_violations_total", len(violations))

    if violations:
        await notify_service.dispatch_violations(
            session,
            user_id,
            agent_name=agent.name,
            run_id=run.id,
            violations=[
                {"policy_type": v.policy_type, "severity": v.severity, "message": v.message}
                for v in violations
            ],
        )
    return run, verdicts


async def get_run(session: AsyncSession, user_id: str, run_id: str) -> Run:
    result = await session.execute(select(Run).where(Run.id == run_id, Run.user_id == user_id))
    run = result.scalar_one_or_none()
    if run is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Run not found.")
    return run


async def list_runs(
    session: AsyncSession,
    user_id: str,
    *,
    agent_id: str | None = None,
    status_filter: str | None = None,
    only_violations: bool = False,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[Run], int]:
    from sqlalchemy import func

    conditions = [Run.user_id == user_id]
    if agent_id:
        conditions.append(Run.agent_id == agent_id)
    if status_filter:
        conditions.append(Run.status == status_filter)
    if only_violations:
        conditions.append(Run.policy_passed.is_(False))

    total = await session.scalar(select(func.count()).select_from(Run).where(*conditions))
    result = await session.execute(
        select(Run)
        .where(*conditions)
        .order_by(Run.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars().all()), int(total or 0)


async def evaluations_for_run(session: AsyncSession, run_id: str) -> list[PolicyEvaluation]:
    result = await session.execute(
        select(PolicyEvaluation).where(PolicyEvaluation.run_id == run_id)
    )
    return list(result.scalars().all())
