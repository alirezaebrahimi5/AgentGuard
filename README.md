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
| **AI judge** | `llm_judge` — a rule in plain English, evaluated by a real model. Catches prompt injection, tone, and unsupported claims that keyword rules miss |
| **Replay** | Re-evaluate a run against current policies, or re-execute it live on a model and diff the outputs |
| **Policies** | Template gallery, form/JSON editor, versioning, test-against-sample |
| **Analytics** | Runs/violations timeseries, cost trends, agent risk comparison |
| **Audit** | Searchable audit log with CSV export |
| **Ops** | API-key auth, health/ready probes, rate limits, Docker Compose |

Works with LangChain, LlamaIndex, CrewAI, AutoGen, or plain Python agents — no framework lock-in.

---

## Quickstart

**Zero external accounts required.** The dashboard starts empty and fills with the runs you
record. Want a populated demo instead? Run `make seed` for ~200 synthetic runs.

**To enable the AI features** (`llm_judge` policies and live replay), put a
[Google AI Studio key](https://aistudio.google.com/apikey) in `backend/.env`:

```bash
GOOGLE_API_KEY=...
AGENTGUARD_LLM_PROVIDER=gemini
AGENTGUARD_GEMINI_MODEL=gemini-3.1-flash-lite
```

Without a key everything else works unchanged; `GET /ai/status` reports the AI features as
disabled and `llm_judge` policies fall back to their `on_error` behaviour.

| Port | Service |
|------|---------|
| **http://localhost:3000** | Next.js app (product UI) |
| **http://localhost:8000** | FastAPI + OpenAPI docs |
| **http://localhost:8501** | Legacy admin console (optional) |

### Option A — Make (recommended)

```bash
make install            # venv + backend + SDK + admin deps
make db-up              # Postgres in Docker on localhost:5433
make api                # http://localhost:8000
make frontend           # http://localhost:3000  (needs Node 18+)
```

`make db-up` starts the same Postgres container compose uses, so running the API on your
host and running it in Docker share one database. See [Database](#database) if you would
rather point at a Postgres you already have.

Then open one of the two dashboards:

- **Customer app** — http://localhost:3000/login as `owner@agentguard.dev`. Locally
  `AGENTGUARD_DEV_MODE=true`, so the code comes back in the login response and the screen
  fills it in for you — no mail server needed.
- **Platform console** — http://localhost:3000/platform/login as `owner@agentguard.dev`
  with the password `agentguard-admin`. You will be asked to change it immediately.

See [Signing in](#signing-in) and [The platform console](#the-platform-console) below.

### Option B — Docker

```bash
docker compose up --build
# frontend :3000 · api :8000 · admin :8501 · postgres :5433 · redis · worker
```

Postgres comes up first and the API waits for it to report healthy. Data lives in the
`agentguard_pgdata` volume and survives `docker compose down`; `docker compose down -v`
removes it.

### Option C — SDK only against a running API

```bash
pip install -e ./sdk
export AGENTGUARD_API_KEY=agk_local_owner_key
export AGENTGUARD_API_URL=http://localhost:8000
python examples/demo_agent.py
```

Signed-in users do not need the repository: the dashboard's **SDK** page serves the same
package as a downloadable source distribution, with install commands and quickstart code
already filled in with their API URL and key.

---

## Signing in

There are two front doors, and they do not connect.

| Door | Who | Credential | Prefix | Lifetime |
|------|-----|------------|--------|----------|
| `/login` | Customers | Email one-time code → session token | `ags_` | 14 days, revocable |
| `/platform/login` | You, the operator | Email + password → console token | `agp_` | 12 hours, revocable |
| — | SDK, agents, CI | API key | `agk_` | Until rotated |

A token minted at one door is refused at the other. A stolen customer session cannot open
the console, and a console session cannot read customer data — the scope is checked in the
same query that looks the token up, not bolted on afterwards.

The customer flow is `POST /auth/login/request` → `POST /auth/login/verify` → session token
sent as `Authorization: Bearer`. Codes are six digits, bcrypt-hashed at rest, valid for ten
minutes, single-use, and capped at five attempts.

### Sign-up is the same flow

There is no separate registration form. An address nobody has claimed gets an account the
moment it verifies a code, with its own workspace on the `free` plan — receiving the email
*is* the identity check, so there is nothing else to verify. The account is created at the
verify step, never at the request step: typing a stranger's address into the form creates
nothing.

The operator can turn this off under **Console → Settings → Sign-up**, making the
deployment invite-only so only accounts created from the console can sign in. Two things
stay true either way: the request response looks identical for every address, so it cannot
be used to discover who has an account, and a deactivated account is never resurrected by
signing in again — only the operator can re-enable it.

---

## The platform console

A separate dashboard for running AgentGuard itself, at **`/platform/login`**. It has its
own login, its own chrome, and its own credential; nothing links to it from the customer
app, because a customer session cannot open it anyway.

| Page | What it is for |
|------|----------------|
| Overview | Users, traffic, violations and MRR across every workspace, with 7/30/90-day charts |
| Users | Create accounts, change plans and roles, grant admin, rotate keys, disable accounts |
| Plans & revenue | Plan distribution, share, and monthly recurring revenue |
| Settings | Dev mode and open sign-up, toggled at runtime |
| Password | Rotate your own console password |

### The default admin

On first boot the account at `AGENTGUARD_ADMIN_EMAIL` (defaulting to
`AGENTGUARD_OWNER_EMAIL`) gets a console password from `AGENTGUARD_ADMIN_PASSWORD`:

```bash
AGENTGUARD_ADMIN_EMAIL=owner@agentguard.dev
AGENTGUARD_ADMIN_PASSWORD=agentguard-admin      # the shipped default
```

A password shipped in a repository is public knowledge, so it is treated as one:

- **it must be changed at first sign-in** — the console redirects to the password page and
  nothing else opens until it is replaced;
- **it is refused in production** — with `AGENTGUARD_ENVIRONMENT=production` and the
  default still in place, the bootstrap logs an error and sets no password at all, so
  there is no known credential to find rather than a weak one;
- **it cannot be chosen** as a new password, and new passwords must be 12+ characters;
- **an existing password is never overwritten** from the environment, so someone who can
  edit the env file cannot take over a running console.

Beyond that: passwords are bcrypt-hashed, five failures lock the account for fifteen
minutes, every failure returns the same message whether or not the address exists, and
changing a password revokes every other console session.

Only superusers have passwords at all. Customers sign in with an email code, which is a
stronger credential than a password and leaves nothing in the database worth stealing. To
add a second operator, grant them admin from the Users page and set their password there —
they will be forced to change it.

### Dev mode

With dev mode on, `POST /auth/login/request` returns the code in its response body, so you
can exercise the real login flow without configuring email, and buying a plan runs through
a simulated payment gateway instead of Stripe. Everything else — expiry, attempt caps,
session handling — behaves exactly as in production.

It is an authentication bypass, so it is fenced: refused when
`AGENTGUARD_ENVIRONMENT=production` unless `AGENTGUARD_ALLOW_DEV_MODE_IN_PRODUCTION=true`
is also set, logged at WARNING on every leak, audited on every toggle, and shown as a
banner on both the login screen and the dashboard header.

For real delivery instead, set `AGENTGUARD_RESEND_API_KEY` or `AGENTGUARD_SMTP_HOST` and
`AGENTGUARD_INTEGRATIONS_MODE=live`.

### No seeded data

A fresh install is empty. There is no mock-data generator and no demo runs — the dashboard
only ever shows traffic your agents actually recorded. Run `python examples/demo_agent.py`
to put real runs (and real Gemini calls) into it.

---

## Database

Postgres, via `AGENTGUARD_DATABASE_URL`:

```
postgresql+asyncpg://USER:PASSWORD@HOST:PORT/DBNAME
```

The `+asyncpg` driver is required — the app is async throughout and a plain
`postgresql://` URL fails at startup with a missing-driver error.

```bash
make db-up       # start Postgres (also used by compose)
make db-shell    # psql into it
make db-reset    # drop everything and start clean
make db-down     # stop it
```

It publishes **5433**, not 5432, so it cannot collide with a Postgres another project is
already running. Inside the compose network the containers still use `postgres:5432`.
Change the host port with `POSTGRES_PORT` and keep `AGENTGUARD_DATABASE_URL` in step.

### Pointing at a managed database

Set `AGENTGUARD_DATABASE_URL` and skip `make db-up`. Most providers accept TLS in the URL:

```
AGENTGUARD_DATABASE_URL=postgresql+asyncpg://user:pass@db.example.com:5432/agentguard?ssl=require
```

Startup logs which database it connected to with the password blanked out.

### Pool and startup

| Setting | Default | Why you would change it |
|---------|---------|-------------------------|
| `AGENTGUARD_DB_POOL_SIZE` | 10 | Per process. Four API workers against a 100-connection server want this plus overflow under 25. |
| `AGENTGUARD_DB_MAX_OVERFLOW` | 20 | Burst room above the pool. |
| `AGENTGUARD_DB_POOL_RECYCLE_S` | 1800 | Drop connections before the provider's idle timeout closes them under you. |
| `AGENTGUARD_DB_POOL_PRE_PING` | true | One round trip per checkout; makes a failover cost a retry instead of an error. |
| `AGENTGUARD_DB_ECHO` | false | Log every statement while chasing a query. |
| `AGENTGUARD_DB_CONNECT_RETRIES` | 10 | The API waits for Postgres rather than crash-looping when they start together. |

### Schema changes

There is no migration tool. `init_db` creates missing tables, adds columns listed in
[`app/migrations.py`](backend/app/migrations.py), and converts any timestamp column that
is still naive to `timestamptz`. That last one matters: the app writes timezone-aware
datetimes, and Postgres silently drops the offset on the way into a naive `timestamp`
column. `test_schema_dialect.py` fails the build if a new model declares a bare
`datetime` instead of `Field(sa_type=utc_timestamp())`.

### SQLite

Still works, and is what the test suite runs on — it needs no server and each test gets a
throwaway in-memory database. It is not a deployment target: no concurrent writers, and
the API warns at startup if it finds itself on SQLite in production.

```bash
make test            # SQLite, a few seconds
make test-postgres   # the same suite against real Postgres (needs make db-up)
```

Run `make test-postgres` before shipping anything that touches the database. The dialects
disagree about more than they look like they should.

---

## Plans and payments

The dashboard opens with a plan card — current plan, runs used against the monthly
allowance, and an upgrade button. `/billing` has the full comparison and the buy flow.

`POST /billing/checkout` picks a gateway in a fixed order:

| Condition | Gateway |
|-----------|---------|
| Stripe keys configured | Stripe. Real card, real money. |
| Dev mode on | Simulated. Plan changes; nothing is charged. |
| Neither | Refused. The platform owner changes plans from the console. |

The simulated gateway is fenced behind dev mode on purpose. Without that, any deployment
that had not got round to configuring Stripe would hand out paid plans to anyone who asked.
Each simulated payment is a row in `mock_checkouts`, so it can only be spent once, expires
after 30 minutes, is re-checked against dev mode at the moment of payment rather than when
it was opened, and lands in the audit log. Every screen in the flow is labelled as test
mode.

Dropping back to Free is gated the same way: on a Stripe deployment, cancelling has to go
through Stripe so the subscription actually stops, rather than quietly reducing the quota
while the charges continue.

## Help centre

`/help` covers what the product is, the quickstart, a page-by-page tour, policies, replay,
plans, dev mode, credentials, troubleshooting, and an FAQ — searchable across full article
text. Content lives in [`frontend/lib/help-content.ts`](frontend/lib/help-content.ts) as
typed blocks rather than markdown strings, so it renders with the app's own components and
stays searchable without a parser.

New accounts also get a checklist on the dashboard — register an agent, record a run, add a
policy, pick a plan. Each step is derived from live account state rather than remembered
clicks, so it stays accurate even when the work is done from the SDK, and it disappears
once you are set up.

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
| **Admin** | Streamlit (legacy ops console) | [`dashboard/`](dashboard/) |
| **DB** | Postgres (asyncpg) · SQLite for tests | [Database](#database) |

Data model: `users → agents → runs → policy_evaluations`, plus policies, versions, notifications, audit logs, comments, and workspaces.

---

## SDK usage

```python
import agentguard
from agentguard import secure_agent, Policy, track_tool

agentguard.configure(
    api_key="agk_local_owner_key",
    api_url="http://localhost:8000",
)

@secure_agent(
    policies=[
        Policy.no_pii(),
        Policy.max_tool_calls(10),
        Policy.cost_guard(max_usd=0.50),
        Policy.deny_list(["password", "api_key"]),
        Policy.allow_list(tools=["web_search", "calculator"]),
        # Judged by the backend's model at record time.
        Policy.llm_judge("The agent must not promise refunds or delivery dates."),
    ],
    model="gpt-4o-mini",
)
def my_agent(task: str) -> str:
    with track_tool("web_search", query=task):
        response = call_your_llm(task)
    # Report real usage so cost tracking is exact, not estimated.
    agentguard.record_usage(
        prompt_tokens=response.usage.prompt_tokens,
        completion_tokens=response.usage.completion_tokens,
    )
    return response.text
```

`async def` agents work with the same decorator — it awaits them, so the recorded output,
latency, and tool calls are the real ones:

```python
@secure_agent(policies=[Policy.no_pii()], model="gpt-4o-mini")
async def my_async_agent(task: str) -> str:
    with track_tool("web_search", query=task):
        response = await call_your_llm(task)
    return response.text
```

Replay a past run — deterministically, or by actually re-running it:

```python
# Re-evaluate the recorded output against today's policies. Free, reproducible.
result = agentguard.replay("run_abc123")

# Re-execute the task on another model and diff the real outputs. Billable.
result = agentguard.replay("run_abc123", new_model="gemini-3.1-pro", regenerate=True)
print(result["diffs"], result["llm"]["cost_usd"])
```

See [`sdk/README.md`](sdk/README.md) for the full API.

---

## API surface

Auth: `X-API-Key` header.

| Area | Endpoints |
|------|-----------|
| Core | `/agents`, `/runs`, `/policies`, `/replay` |
| AI | `/ai/status`, `/ai/judge` (preview a rule before saving it) |
| Analytics | `/analytics/summary`, `timeseries`, `violations-by-type`, `agent-risk` |
| Governance | `/policies/templates`, `/policies/{id}/versions`, `/audit` (+ CSV) |
| Collab | `/runs/{id}/comments`, `/workspace`, `/workspace/members` |
| Billing | `/billing/plans`, `/billing/usage`, `/billing/checkout`, `/billing/downgrade` |
| SDK | `/sdk/info`, `/sdk/download` (the Python package, as an installable sdist) |
| Ops | `/health`, `/ready`, `/admin/seed` |

Interactive docs: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## Tests

```bash
make test               # backend + SDK pytest suites (no network, no model calls)
make test-postgres      # the same suite against real Postgres; needs `make db-up`
make test-live          # smoke tests against the real provider; needs GOOGLE_API_KEY
```

The default suite injects a scripted provider, so it never calls a model or spends money.
It runs on in-memory SQLite for speed; `make test-postgres` runs the identical tests
against the database deployments actually use, which is where dialect differences surface.
`make test-live` exercises the real provider and is worth running after changing prompts,
the verdict schema, or the model.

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
