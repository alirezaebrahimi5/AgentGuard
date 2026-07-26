"""Per-run tracking via context variables.

Inside a ``@secure_agent`` function, record each tool your agent invokes so
policies like ``max_tool_calls`` and ``allow_list`` can see them, and report the
token usage your provider returned so cost tracking is exact rather than estimated::

    import agentguard

    @agentguard.secure_agent(policies=[Policy.max_tool_calls(5)])
    def my_agent(task):
        with agentguard.track_tool("web_search", query=task):
            ...
        response = client.chat(...)
        agentguard.record_usage(
            prompt_tokens=response.usage.prompt_tokens,
            completion_tokens=response.usage.completion_tokens,
        )
        return "done"
"""

from __future__ import annotations

import contextlib
from contextvars import ContextVar
from typing import Any

_current_tools: ContextVar[list[dict[str, Any]] | None] = ContextVar("current_tools", default=None)
_current_usage: ContextVar[dict[str, Any] | None] = ContextVar("current_usage", default=None)


def _begin_capture() -> tuple[object, object]:
    return _current_tools.set([]), _current_usage.set({})


def _collect() -> list[dict[str, Any]]:
    return _current_tools.get() or []


def _collect_usage() -> dict[str, Any]:
    return _current_usage.get() or {}


def _end_capture(token: tuple[object, object]) -> None:
    tools_token, usage_token = token
    _current_tools.reset(tools_token)  # type: ignore[arg-type]
    _current_usage.reset(usage_token)  # type: ignore[arg-type]


def record_usage(
    *,
    prompt_tokens: int | None = None,
    completion_tokens: int | None = None,
    cost_usd: float | None = None,
) -> None:
    """Report real provider token usage for the current run.

    Repeated calls accumulate, so a multi-step agent can report each model call.
    Anything omitted is estimated server-side from content length.
    """
    usage = _current_usage.get()
    if usage is None:
        # Called outside a secured run — no-op but tolerated.
        return
    if prompt_tokens is not None:
        usage["prompt_tokens"] = usage.get("prompt_tokens", 0) + int(prompt_tokens)
    if completion_tokens is not None:
        usage["completion_tokens"] = usage.get("completion_tokens", 0) + int(completion_tokens)
    if cost_usd is not None:
        usage["estimated_cost_usd"] = round(usage.get("estimated_cost_usd", 0.0) + float(cost_usd), 6)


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
