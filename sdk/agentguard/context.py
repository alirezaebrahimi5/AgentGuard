"""Tool-call tracking via context variables.

Inside a ``@secure_agent`` function, record each tool your agent invokes so
policies like ``max_tool_calls`` and ``allow_list`` can see them::

    import agentguard

    @agentguard.secure_agent(policies=[Policy.max_tool_calls(5)])
    def my_agent(task):
        with agentguard.track_tool("web_search", query=task):
            ...
        agentguard.record_tool_call("calculator")
        return "done"
"""

from __future__ import annotations

import contextlib
from contextvars import ContextVar
from typing import Any

_current_tools: ContextVar[list[dict[str, Any]] | None] = ContextVar("current_tools", default=None)


def _begin_capture() -> object:
    return _current_tools.set([])


def _collect() -> list[dict[str, Any]]:
    return _current_tools.get() or []


def _end_capture(token: object) -> None:
    _current_tools.reset(token)  # type: ignore[arg-type]


def record_tool_call(name: str, **metadata: Any) -> None:
    """Record that a tool named ``name`` was invoked in the current run."""
    tools = _current_tools.get()
    if tools is None:
        # Called outside a secured run — no-op but tolerated.
        return
    entry: dict[str, Any] = {"name": name}
    if metadata:
        entry["metadata"] = metadata
    tools.append(entry)


@contextlib.contextmanager
def track_tool(name: str, **metadata: Any):
    """Context manager that records a tool call around a block of code."""
    record_tool_call(name, **metadata)
    yield
