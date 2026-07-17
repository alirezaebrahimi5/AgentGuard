# AgentGuard Python SDK

Record, enforce policies on, and replay your AI agents — with one decorator.

```bash
pip install agentguard          # from PyPI (once published)
pip install -e ./sdk            # from this repo
```

## Configure

```python
import agentguard
agentguard.configure(api_key="agk_demo_local_key", api_url="http://localhost:8000")
```

Or via environment variables:

```bash
export AGENTGUARD_API_KEY=agk_demo_local_key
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

## Tests

```bash
pip install -e ".[dev]"
pytest
```
