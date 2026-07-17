# AgentGuard

**Security, reliability, and compliance for AI agents.**

Record every agent run, enforce safety and cost policies in real time, and replay failures — with one Python decorator and a dashboard your team will actually open.

```python
from agentguard import secure_agent, Policy

@secure_agent(policies=[
    Policy.no_pii(),
    Policy.max_tool_calls(10),
    Policy.cost_guard(max_usd=0.50),
])
def my_agent(task: str) -> str:
    ...
```

<p align="center">
  <img src="docs/screenshots/01-landing.png" alt="AgentGuard landing page" width="100%" />
</p>

<p align="center">
  <a href="#quickstart">Quickstart</a> ·
  <a href="#features">Features</a> ·
  <a href="#architecture">Architecture</a> ·
  <a href="sdk/">SDK</a> ·
  <a href="backend/">API</a> ·
  <a href="docs/project/CHARTER.md">Charter</a>
</p>

---

## Screenshots

### Dashboard — risk, violations, and live activity

![Dashboard](docs/screenshots/02-dashboard.png)

### Runs explorer — inspect inputs, outputs, and policy verdicts

![Runs](docs/screenshots/04-runs.png)

### Policies — templates, versioning, and live test panel

![Policies](docs/screenshots/05-policies.png)

### Analytics — usage, cost, and violation trends

![Analytics](docs/screenshots/06-analytics.png)

### Agents · Audit log · Settings

| Agents | Audit | Settings |
|:---:|:---:|:---:|
| ![Agents](docs/screenshots/03-agents.png) | ![Audit](docs/screenshots/08-audit.png) | ![Settings](docs/screenshots/09-settings.png) |

---

## Features

| Capability | What you get |
|---|---|
| **Record** | Every run: input, output, tools, model, latency, tokens, cost |
| **Enforce** | `no_pii`, `max_tool_calls`, `cost_guard`, `deny_list`, `allow_list` — SDK + server |
| **Replay** | Re-run against a new model or modified input with a field-level diff |
| **Policies** | Template gallery, form/JSON editor, versioning, test-against-sample |
| **Analytics** | Runs/violations timeseries, cost trends, agent risk comparison |
| **Audit** | Searchable audit log with CSV export |
| **Ops** | API-key auth, health/ready probes, rate limits, Docker Compose |

Works with LangChain, LlamaIndex, CrewAI, AutoGen, or plain Python agents — no framework lock-in.

---

## Quickstart

**Zero external accounts.** Mock data (~200 runs, 6 agents, policies) seeds automatically in local/dev.

| Port | Service |
|------|---------|
| **http://localhost:3000** | Next.js app (product UI) |
| **http://localhost:8000** | FastAPI + OpenAPI docs |
| **http://localhost:8501** | Legacy admin console (optional) |

### Option A — Make (recommended)

```bash
make install            # venv + backend + SDK + admin deps
make api                # http://localhost:8000
make frontend           # http://localhost:3000  (needs Node 18+)
```

Demo API key (pre-seeded): `agk_demo_local_key`

### Option B — Docker

```bash
docker compose up --build
# frontend :3000 · api :8000 · admin :8501 · redis · worker
```

### Option C — SDK only against a running API

```bash
pip install -e ./sdk
export AGENTGUARD_API_KEY=agk_demo_local_key
export AGENTGUARD_API_URL=http://localhost:8000
python examples/demo_agent.py
```

---

## Architecture

```
┌─────────────┐     record / evaluate      ┌──────────────────┐
│  Python SDK │ ──────────────────────────▶│  FastAPI backend │
│  @secure_   │     X-API-Key              │  policy engine   │
│  agent()    │◀───────────────────────────│  SQLModel / DB   │
└─────────────┘                            └────────┬─────────┘
                                                    │
                     ┌──────────────────────────────┼──────────────┐
                     ▼                              ▼              ▼
              ┌─────────────┐              ┌─────────────┐  ┌──────────┐
              │  Next.js UI │              │   Celery    │  │  Redis   │
              │  dashboard  │              │   worker    │  │ (opt.)   │
              └─────────────┘              └─────────────┘  └──────────┘
```

| Component | Stack | Path |
|-----------|-------|------|
| **SDK** | Pure Python (`httpx`) | [`sdk/`](sdk/) |
| **Backend** | FastAPI · SQLModel · async SQLAlchemy | [`backend/`](backend/) |
| **Frontend** | Next.js 15 · React 19 · Tailwind · Recharts | [`frontend/`](frontend/) |
| **Admin** | Streamlit (ops / seed) | [`dashboard/`](dashboard/) |
| **DB** | SQLite by default · Postgres via `DATABASE_URL` | — |

Data model: `users → agents → runs → policy_evaluations`, plus policies, versions, notifications, audit logs, comments, and workspaces.

---

## SDK usage

```python
import agentguard
from agentguard import secure_agent, Policy, track_tool

agentguard.configure(
    api_key="agk_demo_local_key",
    api_url="http://localhost:8000",
)

@secure_agent(
    policies=[
        Policy.no_pii(),
        Policy.max_tool_calls(10),
        Policy.cost_guard(max_usd=0.50),
        Policy.deny_list(["password", "api_key"]),
        Policy.allow_list(tools=["web_search", "calculator"]),
    ],
    model="gpt-4o-mini",
)
def my_agent(task: str) -> str:
    with track_tool("web_search", query=task):
        ...
    return "the answer"
```

Replay a past run:

```python
result = agentguard.replay("run_abc123", new_model="gpt-4o")
print(result["diffs"])
```

See [`sdk/README.md`](sdk/README.md) for the full API.

---

## API surface

Auth: `X-API-Key` header.

| Area | Endpoints |
|------|-----------|
| Core | `/agents`, `/runs`, `/policies`, `/replay` |
| Analytics | `/analytics/summary`, `timeseries`, `violations-by-type`, `agent-risk` |
| Governance | `/policies/templates`, `/policies/{id}/versions`, `/audit` (+ CSV) |
| Collab | `/runs/{id}/comments`, `/workspace`, `/workspace/members` |
| Billing | `/billing/plans`, `/billing/usage` |
| Ops | `/health`, `/ready`, `/admin/seed` |

Interactive docs: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## Tests

```bash
make test               # backend + SDK pytest suites
```

---

## Project layout

```
AgentGuard/
├── sdk/                 # pip package `agentguard`
├── backend/             # FastAPI API + policy engine + worker
├── frontend/            # Next.js product UI
├── dashboard/           # Streamlit admin console
├── examples/            # demo_agent.py
├── docs/
│   ├── screenshots/     # README images
│   └── project/         # charter, backlog, board
└── docker-compose.yml
```

---

## Docs

- [Product charter](docs/project/CHARTER.md)
- [Task board](docs/project/BOARD.md)
- [Backend README](backend/README.md) · [SDK README](sdk/README.md) · [Frontend README](frontend/README.md)

---

## License

MIT (SDK). See component directories for details.
