# AgentGuard Python SDK

Record, enforce policies on, and replay your AI agents — with one decorator.

```bash
pip install agentguard                          # from PyPI (once published)
pip install -e ./sdk                            # from this repo
pip install ~/Downloads/agentguard-0.2.0.tar.gz # from the dashboard's SDK page
```

The **SDK** page in the dashboard serves this package as a source distribution, alongside
install commands and quickstart code pre-filled with your API URL and key. That is the
route to give someone who does not have the repository checked out.

## Configure

```python
import agentguard
agentguard.configure(api_key="agk_local_owner_key", api_url="http://localhost:8000")
```

Or via environment variables:

```bash
export AGENTGUARD_API_KEY=agk_local_owner_key
export AGENTGUARD_API_URL=http://localhost:8000
```

## Secure an agent

```python
from agentguard import secure_agent, Policy, track_tool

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

- Every call is **recorded** to the backend (network errors are logged, never crash your agent).
- Policies are **enforced** after the call; a failure raises `PolicyViolation` (set `block=False` to only warn).
- Use `track_tool(name)` / `record_tool_call(name)` so `max_tool_calls` and `allow_list` can see tool usage.

### Async agents

The same decorator handles `async def` — it awaits your agent, so the recorded output,
latency, and tool calls are the real ones and policies check the actual result.

```python
@secure_agent(policies=[Policy.no_pii()], model="gpt-4o-mini")
async def my_agent(task: str) -> str:
    async with httpx.AsyncClient() as http:
        with track_tool("web_search", query=task):
            ...
    return "the answer"

await my_agent("find the invoice")
```

Generator and async-generator agents are rejected at decoration time: their body has not
run when they return, so there would be nothing to record or check. Collect the results
and wrap the function that returns them.

## Replay

```python
import agentguard

result = agentguard.replay("run_abc123", new_model="gpt-4o", modifications={"task": "new input"})
print(result["diffs"])
```

## Policy presets

| Preset | Blocks when… |
|--------|--------------|
| `Policy.no_pii(keywords=[...])` | emails / phones / SSNs / cards / keywords appear |
| `Policy.max_tool_calls(n)` | more than `n` tools invoked |
| `Policy.cost_guard(max_usd=, max_tokens=)` | estimated cost/tokens exceed budget |
| `Policy.deny_list([...])` | any denied term appears in input/output |
| `Policy.allow_list(tools=[...])` | a tool outside the allow-list is used |

`Policy.llm_judge("plain English rule")` is judged by the backend's model, so it needs to
be registered server-side — the local check always passes for it.

## Client

`configure()` returns a client you can also use directly. It keeps one pooled connection
and retries transient failures (408, 429, 5xx) with backoff; 4xx are raised immediately
since they will fail the same way next time.

```python
client = agentguard.get_client()

client.usage()               # current plan, runs used, spend
client.plans()               # what you could upgrade to
client.analytics_summary()   # headline metrics
client.list_runs(limit=20)
client.get_run("run_abc123")
client.list_agents()
client.list_policies()
client.whoami()
```

Push your local policies to the backend so they apply to every run in the workspace, not
just the ones going through this decorator. It matches on name, so it is safe to re-run:

```python
client.sync_policies([Policy.no_pii(), Policy.cost_guard(max_usd=1.0)])
```

Already on asyncio? Use the async client so the event loop is not blocked:

```python
from agentguard import AsyncAgentGuardClient

async with AsyncAgentGuardClient() as client:
    await client.record_run({"agent_name": "my-agent", "output": {"result": "ok"}})
```

## When the backend is unreachable

Recording never raises: failed runs are written to `~/.agentguard/spool.jsonl` and sent on
the next successful call. Each carries an idempotency key from the first attempt, so a run
that gets retried is still stored once. The spool is capped at 1000 runs (oldest dropped)
so an extended outage cannot fill the disk.

| Variable | Default | Purpose |
|----------|---------|---------|
| `AGENTGUARD_API_KEY` | — | your API key |
| `AGENTGUARD_API_URL` | `http://localhost:8000` | backend URL |
| `AGENTGUARD_SPOOL_ENABLED` | `true` | queue failed runs to disk |
| `AGENTGUARD_SPOOL_PATH` | `~/.agentguard/spool.jsonl` | where the queue lives |
| `AGENTGUARD_SPOOL_MAX_ENTRIES` | `1000` | cap before the oldest are dropped |

## Tests

```bash
pip install -e ".[dev]"
pytest
```
