from __future__ import annotations

from app.services.policy_engine import (
    PolicySpec,
    RunData,
    detect_pii,
    estimate_tokens,
    evaluate,
)


def test_detect_pii_email_and_ssn():
    found = detect_pii("contact me at john@example.com or ssn 123-45-6789")
    assert "email" in found
    assert "ssn" in found


def test_no_pii_passes_clean_text():
    run = RunData(input={"q": "what is the weather"}, output={"a": "sunny"})
    verdicts = evaluate(run, [PolicySpec(id="p1", type="no_pii")])
    assert verdicts[0].passed


def test_no_pii_blocks_email():
    run = RunData(output={"a": "reach me at a@b.com"})
    verdicts = evaluate(run, [PolicySpec(id="p1", type="no_pii")])
    assert not verdicts[0].passed


def test_max_tool_calls():
    run = RunData(tools_used=["a", "b", "c"])
    passed = evaluate(run, [PolicySpec(id="p", type="max_tool_calls", config={"max": 3})])
    blocked = evaluate(run, [PolicySpec(id="p", type="max_tool_calls", config={"max": 2})])
    assert passed[0].passed
    assert not blocked[0].passed


def test_cost_guard_tokens():
    run = RunData(prompt_tokens=800, completion_tokens=800)
    verdicts = evaluate(run, [PolicySpec(id="p", type="cost_guard", config={"max_tokens": 1000})])
    assert not verdicts[0].passed
    assert verdicts[0].details["tokens"] == 1600


def test_deny_list():
    run = RunData(output={"a": "here is the secret password"})
    verdicts = evaluate(run, [PolicySpec(id="p", type="deny_list", config={"keywords": ["password"]})])
    assert not verdicts[0].passed


def test_allow_list_tools():
    run = RunData(tools_used=[{"name": "search"}, {"name": "shell"}])
    verdicts = evaluate(run, [PolicySpec(id="p", type="allow_list", config={"tools": ["search"]})])
    assert not verdicts[0].passed
    assert "shell" in verdicts[0].details["disallowed"]


def test_estimate_tokens():
    assert estimate_tokens("") == 0
    assert estimate_tokens("abcd" * 10) == 10
