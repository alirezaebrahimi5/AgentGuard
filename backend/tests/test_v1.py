from __future__ import annotations

import pytest


async def _record_violation(client, agent_id):
    return await client.post(
        "/runs/record",
        json={"agent_id": agent_id, "output": {"a": "email me at x@y.com"}},
    )


async def test_analytics_summary_and_timeseries(client):
    r = await client.post("/agents", json={"name": "a1"})
    agent_id = r.json()["id"]
    await client.post("/policies", json={"name": "pii", "type": "no_pii"})
    await _record_violation(client, agent_id)

    r = await client.get("/analytics/summary")
    assert r.status_code == 200
    body = r.json()
    assert body["total_runs"] >= 1
    assert body["violations"] >= 1
    assert 0 <= body["risk_score"] <= 100

    r = await client.get("/analytics/timeseries", params={"days": 7})
    assert r.status_code == 200
    assert len(r.json()) == 8  # inclusive of today

    r = await client.get("/analytics/violations-by-type")
    assert any(row["type"] == "no_pii" for row in r.json())

    r = await client.get("/analytics/agent-risk")
    assert r.json()[0]["runs"] >= 1


async def test_policy_templates_and_from_template(client):
    r = await client.get("/policies/templates")
    assert r.status_code == 200
    templates = r.json()
    assert len(templates) >= 5

    r = await client.post("/policies/from-template", json={"template_id": "priv-no-pii"})
    assert r.status_code == 201
    policy_id = r.json()["id"]
    assert r.json()["type"] == "no_pii"

    # versioning: create = v1
    r = await client.get(f"/policies/{policy_id}/versions")
    assert r.status_code == 200
    assert r.json()[0]["version"] == 1

    # update bumps a version
    await client.patch(f"/policies/{policy_id}", json={"severity": "low"})
    versions = (await client.get(f"/policies/{policy_id}/versions")).json()
    assert versions[0]["version"] == 2


async def test_from_template_unknown(client):
    r = await client.post("/policies/from-template", json={"template_id": "nope"})
    assert r.status_code == 404


async def test_notification_channels_crud(client):
    r = await client.post(
        "/notifications/channels",
        json={"name": "email me", "type": "email", "target": "me@x.com"},
    )
    assert r.status_code == 201
    channel_id = r.json()["id"]

    r = await client.get("/notifications/channels")
    assert r.json()["total"] == 1
    assert len(r.json()["items"]) == 1

    r = await client.post(f"/notifications/channels/{channel_id}/test")
    assert r.status_code == 200  # email is a stub -> success

    r = await client.delete(f"/notifications/channels/{channel_id}")
    assert r.status_code == 200
    assert (await client.get("/notifications/channels")).json()["total"] == 0


async def test_run_comments(client):
    r = await client.post("/agents", json={"name": "commented"})
    agent_id = r.json()["id"]
    r = await client.post("/runs/record", json={"agent_id": agent_id, "output": {"a": "ok"}})
    run_id = r.json()["run"]["id"]

    r = await client.post(f"/runs/{run_id}/comments", json={"body": "looks fine"})
    assert r.status_code == 201
    assert r.json()["author_email"] == "test@agentguard.dev"

    r = await client.get(f"/runs/{run_id}/comments")
    body = r.json()
    assert body["total"] == 1
    assert len(body["items"]) == 1


async def test_workspace_and_roles(client):
    r = await client.get("/workspace")
    assert r.status_code == 200
    body = r.json()
    assert "name" in body
    assert body.get("audit_retention_days") == 90
    assert body.get("policy_mode") == "enforce"

    r = await client.patch("/workspace", json={"audit_retention_days": 30})
    assert r.status_code == 200
    assert r.json()["audit_retention_days"] == 30

    r = await client.get("/workspace/members")
    assert r.json()[0]["role"] == "admin"

    r = await client.get("/workspace/roles")
    roles = {x["role"] for x in r.json()}
    assert {"admin", "developer", "auditor", "viewer"} <= roles


async def test_audit_log_records_policy_actions(client):
    await client.post("/policies", json={"name": "audited", "type": "no_pii"})
    r = await client.get("/audit")
    assert r.status_code == 200
    actions = {x["action"] for x in r.json()["items"]}
    assert "policy.create" in actions

    r = await client.get("/audit/export")
    assert r.status_code == 200
    assert "action" in r.text


async def test_billing_endpoints(client):
    assert (await client.get("/billing/plans")).status_code == 200
    usage = (await client.get("/billing/usage")).json()
    assert usage["plan"] == "free"
    assert "runs_quota" in usage
    assert usage["stripe_enabled"] is False
    assert usage["integrations_mode"] == "mock"

    # Neither Stripe nor dev mode, so there is nothing to buy with. It used to answer
    # "mock", which read as "a simulated purchase happened" when in fact nothing did.
    # See test_billing_checkout.py for the gateways that do work.
    checkout = await client.post("/billing/checkout", json={"plan_id": "pro"})
    assert checkout.status_code == 200
    body = checkout.json()
    assert body["mock"] is False
    assert body["checkout_url"] is None
    assert body["plan_id"] == "pro"


async def test_workspace_invites(client):
    r = await client.post("/workspace/invites", json={"email": "new@teammate.dev", "role": "developer"})
    assert r.status_code == 201
    assert r.json()["email"] == "new@teammate.dev"
    assert r.json()["status"] == "pending"

    invites = await client.get("/workspace/invites")
    assert invites.status_code == 200
    assert any(i["email"] == "new@teammate.dev" for i in invites.json())


async def test_admin_stats_starts_empty(client):
    """A fresh install reports zeros — nothing is seeded on the user's behalf."""
    stats = await client.get("/admin/stats")
    assert stats.status_code == 200
    body = stats.json()
    assert body["runs"] == 0
    assert body["agents"] == 0
    assert body["violations"] == 0
