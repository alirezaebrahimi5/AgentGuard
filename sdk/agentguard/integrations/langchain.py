"""LangChain integration — record tool calls via callbacks.

Optional dependency: ``pip install langchain-core``

Usage::

    from langchain_core.callbacks import BaseCallbackHandler  # noqa: F401
    from agentguard.integrations.langchain import AgentGuardCallbackHandler

    handler = AgentGuardCallbackHandler(agent_name="research-bot", model="gpt-4o")
    # Pass handler to your LangChain chain / agent executor callbacks list.
"""

from __future__ import annotations

import logging
from typing import Any
from uuid import UUID

from agentguard import context as _ctx

logger = logging.getLogger("agentguard.langchain")

try:
    from langchain_core.callbacks import BaseCallbackHandler

    _LANGCHAIN_AVAILABLE = True
except ImportError:  # pragma: no cover
    BaseCallbackHandler = object  # type: ignore[misc, assignment]
    _LANGCHAIN_AVAILABLE = False


class AgentGuardCallbackHandler(BaseCallbackHandler):  # type: ignore[misc]
    """LangChain callback that records tool invocations for AgentGuard policies.

    Tool-based policies (``max_tool_calls``, ``allow_list``) need tool names in the
    run payload. Attach this handler to chains/agents and combine with
    ``@secure_agent`` or manual ``client.record_run`` for full coverage.
    """

    def __init__(
        self,
        *,
        agent_name: str = "langchain-agent",
        model: str | None = None,
    ) -> None:
        if not _LANGCHAIN_AVAILABLE:
            raise ImportError(
                "langchain-core is required for AgentGuardCallbackHandler. "
                "Install with: pip install langchain-core"
            )
        super().__init__()
        self.agent_name = agent_name
        self.model = model

    def on_tool_start(
        self,
        serialized: dict[str, Any],
        input_str: str,
        *,
        run_id: UUID,
        parent_run_id: UUID | None = None,
        tags: list[str] | None = None,
        metadata: dict[str, Any] | None = None,
        **kwargs: Any,
    ) -> None:
        name = serialized.get("name") or serialized.get("id") or "unknown_tool"
        _ctx.record_tool_call(str(name), input=input_str[:500] if input_str else None)
        logger.debug("Recorded tool start: %s", name)


def is_langchain_available() -> bool:
    return _LANGCHAIN_AVAILABLE
