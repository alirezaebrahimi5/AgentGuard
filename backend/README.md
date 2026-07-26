# AgentGuard Backend (FastAPI)

Record, enforce, and replay AI agent runs.

## Run locally

```bash
make db-up                      # Postgres on localhost:5433, from the repo root
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # defaults match the container make db-up starts
uvicorn app.main:app --reload
```

The API needs Postgres. `AGENTGUARD_DATABASE_URL` points at it and must use the
`postgresql+asyncpg://` driver. See [Database](../README.md#database) for pooling, managed
providers, and how the schema is kept up to date.

- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/health
- The platform owner (`AGENTGUARD_OWNER_EMAIL`) and their API key (`agk_local_owner_key`) are created on startup.

## Auth

Send your key on every request:

```
X-API-Key: agk_local_owner_key
```

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health`, `/ready` | Probes |
| GET | `/auth/me` | Current user |
| GET/POST | `/agents` | List / register agents |
| GET | `/agents/{id}` | Get agent |
| POST | `/runs/record` | Record a run + evaluate policies |
| GET | `/runs` | List runs (filters: `agent_id`, `status`, `only_violations`) |
| GET | `/runs/{id}` | Get run |
| GET | `/runs/{id}/evaluations` | Per-policy verdicts for a run |
| GET/POST | `/policies` | List / create policies |
| GET/PATCH/DELETE | `/policies/{id}` | Manage a policy |
| POST | `/policies/test` | Test policies against a sample payload |
| POST | `/replay` | Replay a recorded run |

## Policy types

`no_pii`, `max_tool_calls`, `cost_guard`, `deny_list`, `allow_list` — see
`app/services/policy_engine.py`.

## Tests

```bash
pytest
```

## Background worker (optional)

```bash
celery -A app.worker.celery_app worker --loglevel=info
```
