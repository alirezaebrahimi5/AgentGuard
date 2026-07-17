from __future__ import annotations

import pytest


async def test_health(client):
    r = await client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


async def test_requires_api_key(client):
    r = await client.get("/agents", headers={"X-API-Key": ""})
    assert r.status_code == 401


async def test_agent_and_run_flow(client):
    # Create an agent.
    r = await client.post("/agents", json={"name": "support-bot", "framework": "langchain"})
    assert r.status_code == 201
    agent_id = r.json()["id"]

    # A blocking PII policy.
    r = await client.post(
        "/policies",
        json={"name": "no-pii", "type": "no_pii", "severity": "critical"},
    )
    assert r.status_code == 201

    # Record a clean run -> passes.
    r = await client.post(
        "/runs/record",
        json={"agent_id": agent_id, "input": {"q": "hi"}, "output": {"a": "hello"},
              "tools_used": ["search"]},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["policy_passed"] is True

    # Record a run leaking an email -> blocked.
    r = await client.post(
        "/runs/record",
        json={"agent_id": agent_id, "output": {"a": "email me at x@y.com"}},
    )
    body = r.json()
    assert body["policy_passed"] is False
    assert body["violation_count"] >= 1
    assert body["run"]["status"] == "blocked"

    # List runs with violation filter.
    r = await client.get("/runs", params={"only_violations": "true"})
    assert r.status_code == 200
    assert r.json()["total"] >= 1


async def test_policy_test_endpoint(client):
    await client.post("/policies", json={"name": "cap", "type": "max_tool_calls",
                                         "config": {"max": 1}})
    r = await client.post(
        "/policies/test",
        json={"tools_used": ["a", "b"]},
    )
    assert r.status_code == 200
    assert r.json()["passed"] is False


async def test_replay_flow(client):
    r = await client.post("/agents", json={"name": "replay-agent"})
    agent_id = r.json()["id"]
    r = await client.post(
        "/runs/record",
        json={"agent_id": agent_id, "input": {"task": "sum"}, "output": {"a": "42"},
              "model": "gpt-4o-mini"},
    )
    run_id = r.json()["run"]["id"]

    r = await client.post(
        "/replay",
        json={"run_id": run_id, "new_model": "gpt-4o", "modifications": {"task": "multiply"}},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["replayed"]["replayed_from"] == run_id
    assert body["replayed"]["model"] == "gpt-4o"
    fields = {d["field"] for d in body["diffs"]}
    assert "input" in fields and "model" in fields


async def test_pagination_envelope(client):
    for i in range(3):
        await client.post("/agents", json={"name": f"agent-{i}"})

    r = await client.get("/agents", params={"limit": 2, "offset": 0})
    assert r.status_code == 200
    body = r.json()
    assert body["limit"] == 2
    assert body["offset"] == 0
    assert body["page"] == 1
    assert body["pages"] >= 2
    assert body["has_next"] is True
    assert body["has_prev"] is False
    assert len(body["items"]) == 2
    assert body["total"] >= 3

    r2 = await client.get("/agents", params={"limit": 2, "offset": 2})
    page2 = r2.json()
    assert page2["page"] == 2
    assert page2["has_prev"] is True

    r3 = await client.get("/policies", params={"limit": 1, "offset": 0})
    assert r3.status_code == 200
    assert "items" in r3.json()
    assert "pages" in r3.json()
