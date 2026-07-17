"""The ``@secure_agent`` decorator: record executions + enforce policies."""

from __future__ import annotations

import functools
import logging
import time
from typing import Any, Callable

from agentguard import context as _ctx
from agentguard.client import AgentGuardClient, get_client
from agentguard.exceptions import PolicyViolation
from agentguard.policies import Policy

logger = logging.getLogger("agentguard")


def _jsonable(value: Any) -> Any:
    """Best-effort conversion to something JSON serializable."""
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [_jsonable(v) for v in value]
    return repr(value)


def secure_agent(
    policies: list[Policy] | None = None,
    *,
    agent_name: str | None = None,
    model: str | None = None,
    record: bool = True,
    enforce: bool = True,
    block: bool = True,
    client: AgentGuardClient | None = None,
) -> Callable:
    """Instrument an agent function.

    Args:
        policies: local policies enforced *after* execution.
        agent_name: logical agent name (defaults to the function name).
        model: model label attached to the run + used for cost estimation.
        record: POST the run to the backend (safe: never raises on network error).
        enforce: evaluate policies locally.
        block: when enforcing, raise :class:`PolicyViolation` on a failed policy.
        client: override the default client.

    Note:
        Enforcement is post-hoc (evaluated after the wrapped call returns). Use
        ``agentguard.track_tool`` / ``record_tool_call`` inside the function so
        tool-based policies can see invocations.
    """
    policies = policies or []

    def decorator(func: Callable) -> Callable:
        name = agent_name or func.__name__

        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            token = _ctx._begin_capture()
            started = time.perf_counter()
            status = "completed"
            output: Any = None
            caught: Exception | None = None
            try:
                output = func(*args, **kwargs)
            except PolicyViolation:
                _ctx._end_capture(token)
                raise
            except Exception as exc:  # noqa: BLE001 — record, then re-raise original
                status = "error"
                caught = exc
            latency_ms = int((time.perf_counter() - started) * 1000)
            tools = _ctx._collect()
            _ctx._end_capture(token)

            run: dict[str, Any] = {
                "agent_name": name,
                "status": status,
                "input": {"args": _jsonable(list(args)), "kwargs": _jsonable(kwargs)},
                "output": _jsonable(output)
                if isinstance(output, dict)
                else {"result": _jsonable(output)},
                "tools_used": tools,
                "metadata": {
                    "model": model,
                    "error": f"{type(caught).__name__}: {caught}" if caught else None,
                    "sdk": "python",
                },
                "model": model,
                "latency_ms": latency_ms,
            }

            verdicts = [p.evaluate(run) for p in policies] if enforce else []
            violations = [v for v in verdicts if not v["passed"]]
            if violations:
                run["status"] = "blocked"
                for v in violations:
                    logger.warning(
                        "AgentGuard policy failed [%s]: %s", v["policy_type"], v["message"]
                    )

            if record:
                (client or get_client()).record_run(run, safe=True)

            if enforce and block and violations:
                raise PolicyViolation(violations)

            if caught is not None:
                raise caught
            return output

        wrapper.__agentguard_policies__ = policies  # type: ignore[attr-defined]
        return wrapper

    return decorator
