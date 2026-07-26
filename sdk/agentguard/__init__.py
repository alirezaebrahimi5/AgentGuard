"""AgentGuard SDK — record, enforce, and replay AI agent runs.

Quickstart::

    from agentguard import secure_agent, Policy

    @secure_agent(policies=[Policy.no_pii(), Policy.max_tool_calls(10)])
    def my_agent(task: str) -> str:
        ...

``async def`` agents are supported by the same decorator::

    @secure_agent(policies=[Policy.no_pii()])
    async def my_async_agent(task: str) -> str:
        ...

Replay a recorded run against a different model::

    import agentguard
    result = agentguard.replay("run_abc123", new_model="gpt-4o")
"""

from agentguard.client import (
    AgentGuardClient,
    AsyncAgentGuardClient,
    configure,
    get_client,
)
from agentguard.context import record_tool_call, record_usage, track_tool
from agentguard.decorators import secure_agent
from agentguard.exceptions import AgentGuardError, PolicyViolation
from agentguard.policies import Policy
from agentguard.replay import replay

__version__ = "0.2.0"

__all__ = [
    "AgentGuardClient",
    "AsyncAgentGuardClient",
    "Policy",
    "secure_agent",
    "replay",
    "configure",
    "get_client",
    "record_tool_call",
    "record_usage",
    "track_tool",
    "PolicyViolation",
    "AgentGuardError",
]
