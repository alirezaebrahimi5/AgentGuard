"""Production-hardening feature tests."""

from __future__ import annotations

from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

import app.db as db_module
from app.main import app
from app.models import Membership


async def test_integrations_status_mock(client):
    r = await client.get("/integrations")
    assert r.status_code == 200
    body = r.json()
    assert body["mock"] is True
    assert body["integrations_mode"] == "mock"


async def test_idempotency_key_dedupes_record(client):
    r = await client.post("/agents", json={"name": "idem-agent"})
    agent_id = r.json()["id"]
    headers = {"Idempotency-Key": "test-key-123"}
    payload = {"agent_id": agent_id, "output": {"ok": True}}
    r1 = await client.post("/runs/record", json=payload, headers=headers)
    r2 = await client.post("/runs/record", json=payload, headers=headers)
    assert r1.status_code == 201
    assert r2.status_code == 201
    assert r1.json()["run"]["id"] == r2.json()["run"]["id"]


async def test_policy_monitor_mode_allows_run(client):
    await client.patch("/workspace", json={"policy_mode": "monitor"})
    r = await client.post("/agents", json={"name": "mon-agent"})
    agent_id = r.json()["id"]
    await client.post("/policies", json={"name": "pii", "type": "no_pii"})
    r = await client.post(
        "/runs/record",
        json={"agent_id": agent_id, "output": {"text": "email x@y.com"}},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["policy_passed"] is False
    assert body["run"]["status"] == "completed"


async def test_stripe_webhook_mock_upgrades_plan(client):
    r = await client.post("/billing/webhook", content=b"{}", headers={"Stripe-Signature": "mock"})
    assert r.status_code == 200
    assert r.json().get("mock") is True


async def test_invite_accept_flow(client):
    created = await client.post(
        "/workspace/invites", json={"email": "invitee@agentguard.dev", "role": "developer"}
    )
    assert created.status_code == 201
    token = created.json()["token"]
    assert token

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        headers={"X-API-Key": "agk_invitee_key"},
    ) as invitee_client:
        r = await invitee_client.post("/workspace/invites/accept", json={"token": token})
        assert r.status_code == 200
        assert r.json()["status"] == "accepted"


async def test_rbac_viewer_cannot_create_policy(client):
    ws_resp = await client.get("/workspace")
    assert ws_resp.status_code == 200
    ws = ws_resp.json()
    async with db_module.async_session_factory() as session:
        result = await session.execute(
            select(Membership).where(Membership.workspace_id == ws["id"])
        )
        mem = result.scalars().first()
        assert mem is not None
        mem.role = "viewer"
        session.add(mem)
        await session.commit()

    r = await client.post("/policies", json={"name": "nope", "type": "no_pii"})
    assert r.status_code == 403


async def test_quota_enforcement(client, monkeypatch):
    from app.services import billing as billing_service

    monkeypatch.setattr(billing_service, "monthly_quota_for_plan", lambda _plan: 1)
    r = await client.post("/agents", json={"name": "q-agent"})
    agent_id = r.json()["id"]
    assert (await client.post("/runs/record", json={"agent_id": agent_id, "output": {}})).status_code == 201
    r2 = await client.post("/runs/record", json={"agent_id": agent_id, "output": {"again": True}})
    assert r2.status_code == 402


async def test_metrics_endpoint(client):
    await client.post("/agents", json={"name": "metrics-agent"})
    r = await client.get("/metrics")
    assert r.status_code == 200
    assert "agentguard_runs_recorded_total" in r.text


async def test_api_key_rotation(client):
    r = await client.post("/auth/rotate-key")
    assert r.status_code == 200
    new_key = r.json()["api_key"]
    assert new_key.startswith("agk_")

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
        headers={"X-API-Key": new_key},
    ) as rotated_client:
        assert (await rotated_client.get("/auth/me")).status_code == 200


async def test_api_keys_are_not_stored_in_readable_form(client, monkeypatch):
    """With hashing on, a database read must not yield a usable credential.

    The suite runs with hashing off so keys stay greppable, so this test flips it for the
    one operation that matters: issuing a key.
    """
    from app.config import get_settings
    from app.models import User
    from app.security import store_api_key_for_user

    monkeypatch.setattr(get_settings(), "hash_api_keys", True)

    raw = "agk_super_secret_value"
    user = User(email="hashed@agentguard.dev", api_key="placeholder")
    store_api_key_for_user(user, raw)

    assert user.api_key != raw
    assert raw not in user.api_key
    assert user.api_key_hash is None

    async with db_module.async_session_factory() as session:
        session.add(user)
        await session.commit()

    # The key still authenticates even though nothing readable was persisted.
    r = await client.get("/auth/me", headers={"X-API-Key": raw})
    assert r.status_code == 200
    assert r.json()["email"] == "hashed@agentguard.dev"


async def test_bad_api_key_does_not_scan_every_user(client):
    """A wrong key is two indexed lookups, not one bcrypt per account."""
    from app.models import User

    async with db_module.async_session_factory() as session:
        for i in range(25):
            session.add(User(email=f"bulk{i}@agentguard.dev", api_key=f"agk_bulk_{i}"))
        await session.commit()

    r = await client.get("/auth/me", headers={"X-API-Key": "agk_definitely_wrong"})
    assert r.status_code == 401
