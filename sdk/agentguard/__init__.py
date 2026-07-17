"""AgentGuard SDK — record, enforce, and replay AI agent runs.

Quickstart::

    from agentguard import secure_agent, Policy

    @secure_agent(policies=[Policy.no_pii(), Policy.max_tool_calls(10)])
    def my_agent(task: str) -> str:
        ...

    # Replay a recorded run against a different model
    import agentguard
    result = agentguard.replay("run_abc123", new_model="gpt-4o")
"""

from agentguard.client import AgentGuardClient, configure, get_client
from agentguard.context import record_tool_call, track_tool
from agentguard.decorators import secure_agent
from agentguard.exceptions import AgentGuardError, PolicyViolation
from agentguard.policies import Policy
from agentguard.replay import replay

__version__ = "0.1.0"

__all__ = [
    "AgentGuardClient",
    "Policy",
    "secure_agent",
    "replay",
    "configure",
    "get_client",
    "record_tool_call",
    "track_tool",
    "PolicyViolation",
    "AgentGuardError",
]
