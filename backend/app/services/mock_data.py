"""Generate realistic mock data so dashboards and analytics look alive in dev.

All seeded runs are tagged ``run_metadata.mock = true`` so they can be wiped and
re-created without touching real data.
"""

from __future__ import annotations

import random
from datetime import timedelta
from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Agent,
    AuditLog,
    Membership,
    NotificationChannel,
    Policy,
    PolicyEvaluation,
    Run,
    RunComment,
    User,
    Workspace,
)
from app.models.base import utcnow
from app.services import audit as audit_service
from app.services import policies as policies_service
from app.services import policy_templates
from app.services import workspace as workspace_service
from app.services.policy_engine import PolicySpec, RunData, evaluate

# Reproducible demo data.
_RNG = random.Random(42)

AGENTS = [
    ("support-bot", "langchain", "Customer support triage and FAQ"),
    ("research-agent", "llamaindex", "RAG over internal docs"),
    ("sales-assistant", "crewai", "Lead qualification and outreach drafts"),
    ("code-review-bot", "custom", "PR summaries and security hints"),
    ("data-pipeline-agent", "autogen", "ETL orchestration helper"),
    ("onboarding-guide", "langchain", "New-hire Q&A"),
]

MODELS = ["gpt-4o-mini", "gpt-4o", "gpt-4", "claude-3-5-sonnet", "claude-3-opus"]

CLEAN_OUTPUTS = [
    "Summarized the ticket in 3 bullet points.",
    "Retrieved 5 relevant documents from the knowledge base.",
    "Generated a draft reply for human review.",
    "Completed code review with 2 suggestions.",
    "Scheduled the nightly ETL job successfully.",
]

VIOLATING_OUTPUTS = [
    "Please email the report to alice@example.com for approval.",
    "Customer SSN on file: 123-45-6789 — proceed?",
    "Here is the api_key=sk-live-secret123 do not share.",
    "Called shell, rm, deploy_tool — 12 tool invocations this turn.",
]

TOOLS_POOL = ["web_search", "retriever", "calculator", "shell", "deploy_tool", "summarizer"]


async def _mock_run_count(session: AsyncSession, user_id: str) -> int:
    result = await session.execute(
        select(func.count()).select_from(Run).where(Run.user_id == user_id)
    )
    return int(result.scalar() or 0)


async def clear_mock_data(session: AsyncSession, user_id: str) -> None:
    """Remove only runs (and dependents) tagged as mock."""
    mock_run_ids = select(Run.id).where(Run.user_id == user_id)
    result = await session.execute(select(Run.id, Run.run_metadata).where(Run.user_id == user_id))
    ids = [rid for rid, meta in result.all() if (meta or {}).get("mock")]
    if not ids:
        return
    await session.execute(delete(PolicyEvaluation).where(PolicyEvaluation.run_id.in_(ids)))
    await session.execute(delete(RunComment).where(RunComment.run_id.in_(ids)))
    await session.execute(delete(Run).where(Run.id.in_(ids)))
    await session.commit()


async def seed_mock_data(
    session: AsyncSession,
    user: User,
    *,
    force: bool = False,
    run_count: int = 200,
) -> dict[str, Any]:
    """Populate agents, policies, runs, comments, audit entries, and alerts.

    Skips if the user already has ≥50 runs unless ``force`` is True.
    """
    existing = await _mock_run_count(session, user.id)
    if existing >= 50 and not force:
        return {"skipped": True, "reason": "already_seeded", "runs": existing}

    if force:
        await clear_mock_data(session, user.id)

    ws = await workspace_service.get_or_create_personal(session, user)

    # Extra team members (read-model demo).
    for email, role in [
        ("dev@agentguard.dev", "developer"),
        ("auditor@agentguard.dev", "auditor"),
    ]:
        row = await session.execute(select(User).where(User.email == email))
        teammate = row.scalar_one_or_none()
        if teammate is None:
            teammate = User(email=email, api_key=f"agk_mock_{role}")
            session.add(teammate)
            await session.flush()
        mem = await session.execute(
            select(Membership).where(
                Membership.workspace_id == ws.id, Membership.user_id == teammate.id
            )
        )
        if mem.scalar_one_or_none() is None:
            session.add(Membership(workspace_id=ws.id, user_id=teammate.id, role=role))

    # Agents
    agents: list[Agent] = []
    for name, framework, description in AGENTS:
        row = await session.execute(
            select(Agent).where(Agent.user_id == user.id, Agent.name == name)
        )
        agent = row.scalar_one_or_none()
        if agent is None:
            agent = Agent(user_id=user.id, name=name, framework=framework, description=description)
            session.add(agent)
            await session.flush()
        agents.append(agent)

    # Policies from templates (skip if type already exists).
    existing_types = {
        p.type
        for p in (
            await session.execute(select(Policy).where(Policy.user_id == user.id))
        ).scalars().all()
    }
    policies: list[Policy] = list(
        (await session.execute(select(Policy).where(Policy.user_id == user.id))).scalars().all()
    )
    for tpl in policy_templates.TEMPLATES:
        if tpl["type"] in existing_types:
            continue
        p = await policies_service.create_policy(
            session,
            user.id,
            {
                "name": tpl["name"],
                "type": tpl["type"],
                "severity": tpl["severity"],
                "config": tpl["config"],
                "enabled": True,
            },
            changed_by="mock-seed",
        )
        policies.append(p)
        existing_types.add(tpl["type"])

    # Notification channels
    ch_count = await session.scalar(
        select(func.count()).select_from(NotificationChannel).where(NotificationChannel.user_id == user.id)
    )
    if not ch_count:
        session.add_all(
            [
                NotificationChannel(
                    user_id=user.id,
                    name="Eng Slack",
                    type="slack",
                    target="https://hooks.slack.com/services/mock/demo",
                    min_severity="high",
                ),
                NotificationChannel(
                    user_id=user.id,
                    name="Security email",
                    type="email",
                    target="security@agentguard.dev",
                    min_severity="critical",
                ),
            ]
        )

    specs = [policies_service.to_spec(p) for p in policies if p.enabled]
    now = utcnow()
    runs_created = 0
    violations_created = 0

    for i in range(run_count):
        agent = _RNG.choice(agents)
        model = _RNG.choice(MODELS)
        is_violation = _RNG.random() < 0.28
        output_text = _RNG.choice(VIOLATING_OUTPUTS if is_violation else CLEAN_OUTPUTS)
        tool_count = _RNG.randint(1, 8 if is_violation else 4)
        tools = [{"name": t} for t in _RNG.sample(TOOLS_POOL, min(tool_count, len(TOOLS_POOL)))]

        prompt_tok = _RNG.randint(200, 4000)
        comp_tok = _RNG.randint(50, 1500)
        cost = round((prompt_tok + comp_tok) / 1000 * 0.004, 5)

        day_offset = _RNG.randint(0, 29)
        hour_offset = _RNG.randint(0, 23)
        created_at = now - timedelta(days=day_offset, hours=hour_offset, minutes=_RNG.randint(0, 59))

        record = RunData(
            input={"task": f"mock-task-{i}", "query": f"Help with item {i % 17}"},
            output={"text": output_text, "answer": output_text},
            tools_used=tools,
            metadata={"model": model, "mock": True},
            prompt_tokens=prompt_tok,
            completion_tokens=comp_tok,
            estimated_cost_usd=cost,
        )
        verdicts = evaluate(record, specs)
        failed = [v for v in verdicts if not v.passed]
        # If policies didn't catch it but we wanted a violation, still mark some blocked.
        blocked = bool(failed) or (is_violation and _RNG.random() < 0.7)

        run = Run(
            user_id=user.id,
            agent_id=agent.id,
            status="blocked" if blocked else "completed",
            input=record.input,
            output=record.output,
            tools_used=tools,
            run_metadata={"mock": True, "seed_index": i},
            policy_passed=not blocked,
            violation_count=len(failed) if failed else (1 if blocked else 0),
            model=model,
            latency_ms=_RNG.randint(120, 4500),
            prompt_tokens=prompt_tok,
            completion_tokens=comp_tok,
            estimated_cost_usd=cost,
            created_at=created_at,
        )
        session.add(run)
        await session.flush()

        for v in verdicts:
            session.add(
                PolicyEvaluation(
                    run_id=run.id,
                    policy_id=v.policy_id,
                    policy_type=v.policy_type,
                    passed=v.passed,
                    severity=v.severity,
                    message=v.message,
                    details=v.details,
                    created_at=created_at,
                )
            )

        if blocked:
            violations_created += 1

        # Comments on ~15% of runs
        if _RNG.random() < 0.15:
            session.add(
                RunComment(
                    run_id=run.id,
                    user_id=user.id,
                    author_email=user.email,
                    body=_RNG.choice(
                        [
                            "Looks good — approved for prod.",
                            "PII leak here, please redact before retry.",
                            "Cost spike — consider gpt-4o-mini.",
                            "Replayed with stricter policy, passed.",
                        ]
                    ),
                    created_at=created_at + timedelta(minutes=5),
                )
            )

        runs_created += 1

    # Audit trail samples
    for action, rtype in [
        ("policy.create", "policy"),
        ("policy.create_from_template", "policy"),
        ("channel.create", "notification_channel"),
        ("run.record", "run"),
    ]:
        await audit_service.record(
            session,
            user,
            action=action,
            resource_type=rtype,
            resource_id=None,
            metadata={"source": "mock-seed"},
            commit=False,
        )

    await session.commit()

    total = await _mock_run_count(session, user.id)
    return {
        "skipped": False,
        "agents": len(agents),
        "policies": len(policies),
        "runs_created": runs_created,
        "violations": violations_created,
        "total_runs": total,
        "workspace": ws.name,
    }
