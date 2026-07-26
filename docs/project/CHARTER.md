# AgentGuard — Project Charter

**Product:** AgentGuard — Python SDK + SaaS for AI agent security, reliability, and compliance.
**Owner:** Solo backend engineer.
**Version:** 1.0 (MVP) — July 2026.

> Note: The spec called this "AgentSecure". We ship under the repo name **AgentGuard**
> (pip package `agentguard`) to match this workspace. Rename is a find/replace away.

## Goal
Give Python AI developers (LangChain, LlamaIndex, CrewAI, custom agents) a one-decorator
way to **record agent executions**, **enforce safety/cost policies at runtime**, and
**replay** past runs — backed by a lightweight SaaS API + dashboard.

## MVP Scope (this build)
- **SDK** (`agentguard`): `@secure_agent(...)` decorator, `Policy` presets, local policy
  enforcement, run recording to the API, and `replay()`.
- **Backend API** (FastAPI): API-key auth, agents, runs (record/list/get), policies CRUD,
  policy evaluation, replay endpoint, health/ready.
- **Policy engine:** block PII, max tool calls, cost/token guard, allow/deny lists.
- **Dashboard** (Streamlit): login (API key), agents, runs explorer, run detail, replay,
  policy manager.
- **Persistence:** async SQLAlchemy/SQLModel on Postgres (asyncpg). SQLite is kept working
  for the test suite only.
- **Ops:** Docker + docker-compose (api, worker, postgres, redis, dashboard), pytest,
  `.env.example`, quickstart README, demo agent.

## Out of Scope (post-MVP / V1)
Stripe billing UI, Slack/email alerting, multi-user RBAC, SSO, visual rule builder,
PDF reports, analytics heatmaps, Next.js polished frontend. (Hooks/notes left in code.)

## Key Decisions
- **Postgres as the database.** SQLite was the original zero-config default, but it has no
  concurrent writers and it hid real bugs — aware datetimes going into naive timestamp
  columns only failed once the app met Postgres. `make db-up` keeps setup to one command,
  and the suite still runs on SQLite so tests need no server. Tables are auto-created on
  startup with a small patch step; Alembic can be layered in later.
- **API-key auth** for MVP instead of full Supabase Auth — simpler, works offline, and is
  the natural auth model for an SDK. Supabase remains the target Postgres/Auth provider.
- **Replay runs inline** in the API for MVP; Celery/Redis are wired for when replays get
  heavy, but the product works without Redis running.
- **Policy logic duplicated** (lightweight) in the SDK for local enforcement and canonically
  in the backend for server-side evaluation. Acceptable for MVP; unify later.

## Risks
- LLM re-execution during replay is provider-dependent → replay is deterministic over
  *recorded* data by default; live re-run is opt-in and behind a provider adapter.
- PII detection via keywords/regex is best-effort, not compliance-grade → documented.

## Milestones
- **M1** Backend core + models + API + policy engine.
- **M2** SDK (record + enforce + replay).
- **M3** Streamlit dashboard.
- **M4** Tests, Docker, docs, end-to-end verification.
