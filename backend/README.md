# AgentGuard Backend (FastAPI)

Record, enforce, and replay AI agent runs.

## Run locally

```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # optional; SQLite defaults work as-is
uvicorn app.main:app --reload
```

- API docs: http://localhost:8000/docs
- Health: http://localhost:8000/health
- A demo user + API key (`agk_demo_local_key`) is seeded on startup.

## Auth

Send your key on every request:

```
X-API-Key: agk_demo_local_key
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
