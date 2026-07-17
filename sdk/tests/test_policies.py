from __future__ import annotations

from agentguard import Policy


def test_no_pii_preset_blocks_email():
    p = Policy.no_pii()
    result = p.evaluate({"input": {}, "output": {"a": "mail me at x@y.com"}})
    assert result["passed"] is False


def test_max_tool_calls_preset():
    p = Policy.max_tool_calls(2)
    assert p.evaluate({"tools_used": ["a", "b"]})["passed"] is True
    assert p.evaluate({"tools_used": ["a", "b", "c"]})["passed"] is False


def test_cost_guard_usd():
    p = Policy.cost_guard(max_usd=0.0001)
    run = {"prompt_tokens": 1000, "completion_tokens": 0, "model": "gpt-4o"}
    assert p.evaluate(run)["passed"] is False


def test_deny_list():
    p = Policy.deny_list(["secret"])
    assert p.evaluate({"output": {"a": "the secret sauce"}})["passed"] is False


def test_allow_list():
    p = Policy.allow_list(tools=["search"])
    run = {"tools_used": [{"name": "search"}, {"name": "rm -rf"}]}
    assert p.evaluate(run)["passed"] is False


def test_to_dict_shape():
    d = Policy.max_tool_calls(5).to_dict()
    assert d["type"] == "max_tool_calls"
    assert d["config"]["max"] == 5
