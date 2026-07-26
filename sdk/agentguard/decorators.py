"""The ``@secure_agent`` decorator: record executions + enforce policies."""

from __future__ import annotations

import functools
import inspect
import logging
import time
from collections.abc import Callable
from typing import Any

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


def _build_run(
    *,
    name: str,
    model: str | None,
    args: tuple,
    kwargs: dict,
    output: Any,
    status: str,
    caught: Exception | None,
    latency_ms: int,
    tools: list[dict[str, Any]],
    usage: dict[str, Any],
) -> dict[str, Any]:
    return {
        "agent_name": name,
        "status": status,
        "input": {"args": _jsonable(list(args)), "kwargs": _jsonable(kwargs)},
        "output": _jsonable(output) if isinstance(output, dict) else {"result": _jsonable(output)},
        "tools_used": tools,
        "metadata": {
            "model": model,
            "error": f"{type(caught).__name__}: {caught}" if caught else None,
            "sdk": "python",
        },
        "model": model,
        "latency_ms": latency_ms,
        **usage,
    }


def _evaluate(run: dict[str, Any], policies: list[Policy], enforce: bool) -> list[dict[str, Any]]:
    if not enforce:
        return []
    violations = [v for v in (p.evaluate(run) for p in policies) if not v["passed"]]
    if violations:
        run["status"] = "blocked"
        for v in violations:
            logger.warning("AgentGuard policy failed [%s]: %s", v["policy_type"], v["message"])
    return violations


def _reject_generators(func: Callable, name: str) -> None:
    """Refuse to wrap a generator, rather than record one and call it an answer.

    A generator function returns immediately with a generator object; the body has not
    run. Wrapping one would record ``<generator object ...>`` as the output, time the
    call at roughly zero, miss every tool call, and — worst — hand that placeholder to
    the policies, so ``no_pii`` and ``deny_list`` would pass on output they never saw.
    Failing at import time is far kinder than silently not enforcing anything.
    """
    if inspect.isasyncgenfunction(func) or inspect.isgeneratorfunction(func):
        kind = "an async generator" if inspect.isasyncgenfunction(func) else "a generator"
        raise TypeError(
            f"@secure_agent cannot wrap {name!r}: it is {kind} function, and its body has "
            "not run by the time it returns, so there is no output to record or check. "
            "Collect the results first and wrap the function that returns them."
        )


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
    """Instrument an agent function. Works on both ``def`` and ``async def``.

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
        tool-based policies can see invocations, and ``agentguard.record_usage`` to
        report real provider token counts.

        ``llm_judge`` policies are evaluated by the backend on record, not here.
    """
    policies = policies or []

    def decorator(func: Callable) -> Callable:
        name = agent_name or func.__name__
        _reject_generators(func, name)

        def settle(
            args: tuple,
            kwargs: dict,
            output: Any,
            status: str,
            caught: Exception | None,
            started: float,
            token: Any,
        ) -> tuple[dict[str, Any], list[dict[str, Any]]]:
            """Shared tail: snapshot the context, build the run, check it, send it."""
            latency_ms = int((time.perf_counter() - started) * 1000)
            tools = _ctx._collect()
            usage = _ctx._collect_usage()
            _ctx._end_capture(token)

            run = _build_run(
                name=name,
                model=model,
                args=args,
                kwargs=kwargs,
                output=output,
                status=status,
                caught=caught,
                latency_ms=latency_ms,
                tools=tools,
                usage=usage,
            )
            violations = _evaluate(run, policies, enforce)
            if record:
                (client or get_client()).record_run(run, safe=True)
            return run, violations

        if inspect.iscoroutinefunction(func):

            @functools.wraps(func)
            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                token = _ctx._begin_capture()
                started = time.perf_counter()
                status = "completed"
                output: Any = None
                caught: Exception | None = None
                try:
                    output = await func(*args, **kwargs)
                except PolicyViolation:
                    _ctx._end_capture(token)
                    raise
                except Exception as exc:  # noqa: BLE001 — record, then re-raise original
                    status = "error"
                    caught = exc

                _, violations = settle(args, kwargs, output, status, caught, started, token)

                if enforce and block and violations:
                    raise PolicyViolation(violations)
                if caught is not None:
                    raise caught
                return output

            async_wrapper.__agentguard_policies__ = policies  # type: ignore[attr-defined]
            return async_wrapper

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

            _, violations = settle(args, kwargs, output, status, caught, started, token)

            if enforce and block and violations:
                raise PolicyViolation(violations)
            if caught is not None:
                raise caught
            return output

        wrapper.__agentguard_policies__ = policies  # type: ignore[attr-defined]
        return wrapper

    return decorator
