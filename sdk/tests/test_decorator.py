from __future__ import annotations

import agentguard
import pytest
from agentguard import Policy, PolicyViolation, secure_agent


def test_decorator_records_nothing_when_disabled_and_returns_value():
    @secure_agent(policies=[], record=False)
    def agent(x):
        return x * 2

    assert agent(21) == 42


def test_decorator_tracks_tools_and_blocks_on_limit():
    @secure_agent(policies=[Policy.max_tool_calls(1)], record=False)
    def agent(task):
        agentguard.record_tool_call("search")
        agentguard.record_tool_call("shell")
        return "done"

    with pytest.raises(PolicyViolation) as exc:
        agent("do stuff")
    assert any(v["policy_type"] == "max_tool_calls" for v in exc.value.violations)


def test_decorator_blocks_pii_in_output():
    @secure_agent(policies=[Policy.no_pii()], record=False)
    def agent():
        return "reach me at john@example.com"

    with pytest.raises(PolicyViolation):
        agent()


def test_track_tool_context_manager():
    seen = {}

    @secure_agent(policies=[Policy.allow_list(tools=["search"])], record=False, block=False)
    def agent():
        with agentguard.track_tool("search", query="hi"):
            pass
        return "ok"

    # block=False -> should not raise even though allow_list passes here anyway
    assert agent() == "ok"


def test_original_exception_propagates():
    @secure_agent(record=False)
    def agent():
        raise ValueError("boom")

    with pytest.raises(ValueError, match="boom"):
        agent()
