"""``@secure_agent`` must treat ``async def`` agents exactly like sync ones.

Before async was supported the decorator returned the coroutine without awaiting it,
so the recorded output was ``<coroutine object ...>``: policies inspected that
placeholder, passed, and the agent looked guarded while nothing was being checked.
These tests exist to keep that from coming back.
"""

from __future__ import annotations

import asyncio

import agentguard
import pytest
from agentguard import Policy, PolicyViolation, secure_agent


async def test_async_agent_returns_the_awaited_value():
    @secure_agent(record=False)
    async def agent(x):
        await asyncio.sleep(0)
        return x * 2

    assert await agent(21) == 42


async def test_async_agent_output_is_checked_by_policies():
    @secure_agent(policies=[Policy.no_pii()], record=False)
    async def agent():
        await asyncio.sleep(0)
        return "reach me at john@example.com"

    with pytest.raises(PolicyViolation):
        await agent()


async def test_async_agent_records_the_real_output_not_a_coroutine():
    captured: list[dict] = []

    class Recorder:
        def record_run(self, run, **_kwargs):
            captured.append(run)

    @secure_agent(record=True, client=Recorder())
    async def agent():
        await asyncio.sleep(0)
        return "the answer"

    await agent()
    assert captured[0]["output"] == {"result": "the answer"}
    assert "coroutine" not in str(captured[0]["output"])


async def test_async_agent_captures_tool_calls():
    captured: list[dict] = []

    class Recorder:
        def record_run(self, run, **_kwargs):
            captured.append(run)

    @secure_agent(record=True, client=Recorder())
    async def agent():
        with agentguard.track_tool("search", query="hi"):
            await asyncio.sleep(0)
        agentguard.record_tool_call("calculator")
        return "ok"

    await agent()
    assert [t["name"] for t in captured[0]["tools_used"]] == ["search", "calculator"]


async def test_async_agent_blocks_on_tool_limit():
    @secure_agent(policies=[Policy.max_tool_calls(1)], record=False)
    async def agent():
        agentguard.record_tool_call("search")
        agentguard.record_tool_call("shell")
        await asyncio.sleep(0)
        return "done"

    with pytest.raises(PolicyViolation):
        await agent()


async def test_async_agent_latency_reflects_the_await():
    captured: list[dict] = []

    class Recorder:
        def record_run(self, run, **_kwargs):
            captured.append(run)

    @secure_agent(record=True, client=Recorder())
    async def agent():
        await asyncio.sleep(0.05)
        return "slow"

    await agent()
    # A coroutine that was never awaited would clock in at ~0ms.
    assert captured[0]["latency_ms"] >= 40


async def test_async_agent_records_usage():
    captured: list[dict] = []

    class Recorder:
        def record_run(self, run, **_kwargs):
            captured.append(run)

    @secure_agent(record=True, client=Recorder())
    async def agent():
        await asyncio.sleep(0)
        agentguard.record_usage(prompt_tokens=10, completion_tokens=5)
        return "ok"

    await agent()
    assert captured[0]["prompt_tokens"] == 10
    assert captured[0]["completion_tokens"] == 5


async def test_async_original_exception_propagates_and_is_recorded_as_error():
    captured: list[dict] = []

    class Recorder:
        def record_run(self, run, **_kwargs):
            captured.append(run)

    @secure_agent(record=True, client=Recorder())
    async def agent():
        await asyncio.sleep(0)
        raise ValueError("boom")

    with pytest.raises(ValueError, match="boom"):
        await agent()
    assert captured[0]["status"] == "error"
    assert "ValueError: boom" in captured[0]["metadata"]["error"]


async def test_concurrent_async_agents_do_not_mix_tool_calls():
    """Each task gets its own context, so gathered agents must not see each other."""
    captured: list[dict] = []

    class Recorder:
        def record_run(self, run, **_kwargs):
            captured.append(run)

    @secure_agent(record=True, client=Recorder())
    async def agent(tool_name, delay):
        agentguard.record_tool_call(tool_name)
        await asyncio.sleep(delay)
        return tool_name

    await asyncio.gather(agent("alpha", 0.02), agent("beta", 0.01))

    by_agent = {run["tools_used"][0]["name"] for run in captured}
    assert by_agent == {"alpha", "beta"}
    assert all(len(run["tools_used"]) == 1 for run in captured)


def test_decorator_preserves_coroutine_function_identity():
    @secure_agent(record=False)
    async def agent():
        return "ok"

    assert asyncio.iscoroutinefunction(agent)
    assert agent.__name__ == "agent"


def test_generator_agent_is_rejected_at_decoration_time():
    with pytest.raises(TypeError, match="generator"):

        @secure_agent(record=False)
        def streaming_agent():
            yield "chunk"


def test_async_generator_agent_is_rejected_at_decoration_time():
    with pytest.raises(TypeError, match="async generator"):

        @secure_agent(record=False)
        async def streaming_agent():
            yield "chunk"
