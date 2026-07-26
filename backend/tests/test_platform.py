"""Platform owner console: superuser gating, user provisioning, plan assignment."""

from __future__ import annotations

import pytest
from sqlalchemy import select

import app.db as db_module
from app.models import User

pytestmark = pytest.mark.asyncio

OWNER = {"X-API-Key": "agk_owner_key"}


async def user_id_for(email: str) -> str:
    async with db_module.async_session_factory() as session:
        row = (await session.execute(select(User).where(User.email == email))).scalar_one()
        return row.id


# --------------------------------------------------------------------------- gating


@pytest.mark.parametrize(
    "method,path",
    [
        ("get", "/platform/overview"),
        ("get", "/platform/settings"),
        ("get", "/platform/users"),
    ],
)
async def test_non_owner_is_refused(client, auth_headers, method, path):
    r = await getattr(client, method)(path, headers=auth_headers)
    assert r.status_code == 403
    assert "owner" in r.json()["error"]["message"].lower()


async def test_non_owner_cannot_create_users(client, auth_headers):
    r = await client.post(
        "/platform/users", json={"email": "sneaky@example.com"}, headers=auth_headers
    )
    assert r.status_code == 403


async def test_anonymous_is_refused(client):
    r = await client.get("/platform/overview", headers={"X-API-Key": ""})
    assert r.status_code == 401


async def test_owner_sees_the_overview(client):
    r = await client.get("/platform/overview", headers=OWNER)
    assert r.status_code == 200
    body = r.json()
    assert body["settings"]["dev_mode"] is False
    assert body["stats"]["total_users"] >= 4
    assert {p["id"] for p in body["plans"]} == {"free", "pro", "enterprise"}


# --------------------------------------------------------------------------- dev mode


async def test_owner_toggles_dev_mode(client):
    on = await client.patch("/platform/settings", json={"dev_mode": True}, headers=OWNER)
    assert on.json()["dev_mode"] is True

    # Visible to the public login endpoint straight away.
    assert (await client.get("/auth/config")).json()["dev_mode"] is True

    off = await client.patch("/platform/settings", json={"dev_mode": False}, headers=OWNER)
    assert off.json()["dev_mode"] is False
    assert (await client.get("/auth/config")).json()["dev_mode"] is False


async def test_dev_mode_toggle_is_audited(client):
    await client.patch("/platform/settings", json={"dev_mode": True}, headers=OWNER)
    audit = await client.get("/audit?action=platform.dev_mode", headers=OWNER)
    entries = audit.json()["items"]
    assert entries and entries[0]["metadata"]["dev_mode"] is True


# --------------------------------------------------------------------------- users


async def test_create_user_with_a_plan(client):
    r = await client.post(
        "/platform/users",
        json={"email": "Customer@Example.com", "full_name": "Ada", "plan": "pro"},
        headers=OWNER,
    )
    assert r.status_code == 201
    body = r.json()
    assert body["user"]["email"] == "customer@example.com"
    assert body["user"]["plan"] == "pro"
    assert body["api_key"].startswith("agk_")
    assert body["user"]["workspace_id"]


async def test_created_user_can_sign_in_and_use_their_key(client):
    created = (
        await client.post("/platform/users", json={"email": "new@example.com"}, headers=OWNER)
    ).json()

    key_works = await client.get("/auth/me", headers={"X-API-Key": created["api_key"]})
    assert key_works.status_code == 200
    assert key_works.json()["email"] == "new@example.com"

    await client.patch("/platform/settings", json={"dev_mode": True}, headers=OWNER)
    code = (
        await client.post("/auth/login/request", json={"email": "new@example.com"})
    ).json()["dev_code"]
    signed_in = await client.post(
        "/auth/login/verify", json={"email": "new@example.com", "code": code}
    )
    assert signed_in.status_code == 200


async def test_duplicate_email_is_rejected(client):
    await client.post("/platform/users", json={"email": "dupe@example.com"}, headers=OWNER)
    again = await client.post(
        "/platform/users", json={"email": "dupe@example.com"}, headers=OWNER
    )
    assert again.status_code == 409


async def test_unknown_plan_is_rejected(client):
    r = await client.post(
        "/platform/users", json={"email": "x@example.com", "plan": "platinum"}, headers=OWNER
    )
    assert r.status_code == 400


async def test_change_a_users_plan(client):
    uid = await user_id_for("test@agentguard.dev")
    r = await client.patch(f"/platform/users/{uid}", json={"plan": "enterprise"}, headers=OWNER)
    assert r.status_code == 200
    assert r.json()["plan"] == "enterprise"

    # The change is what billing and quota enforcement read.
    usage = await client.get("/billing/usage")
    assert usage.json()["plan"] == "enterprise"


async def test_change_a_users_role(client):
    uid = await user_id_for("test@agentguard.dev")
    r = await client.patch(f"/platform/users/{uid}", json={"role": "viewer"}, headers=OWNER)
    assert r.json()["role"] == "viewer"

    denied = await client.post("/policies", json={"name": "nope", "type": "no_pii", "config": {}})
    assert denied.status_code == 403


async def test_owner_cannot_demote_or_disable_themselves(client):
    uid = await user_id_for("owner@agentguard.dev")
    demote = await client.patch(f"/platform/users/{uid}", json={"is_superuser": False}, headers=OWNER)
    assert demote.status_code == 400
    disable = await client.patch(f"/platform/users/{uid}", json={"is_active": False}, headers=OWNER)
    assert disable.status_code == 400
    delete = await client.delete(f"/platform/users/{uid}", headers=OWNER)
    assert delete.status_code == 400


async def test_deleting_a_user_deactivates_rather_than_erases(client):
    """Audit trails reference the actor; hard deletes would orphan them."""
    uid = await user_id_for("viewer@agentguard.dev")
    r = await client.delete(f"/platform/users/{uid}", headers=OWNER)
    assert r.status_code == 204

    listed = (await client.get("/platform/users?q=viewer", headers=OWNER)).json()
    assert listed[0]["is_active"] is False

    assert (await client.get("/auth/me", headers={"X-API-Key": "agk_viewer_key"})).status_code == 401


async def test_rotate_a_users_key(client):
    uid = await user_id_for("invitee@agentguard.dev")
    r = await client.post(f"/platform/users/{uid}/rotate-key", headers=OWNER)
    new_key = r.json()["api_key"]
    assert new_key.startswith("agk_")

    assert (await client.get("/auth/me", headers={"X-API-Key": new_key})).status_code == 200
    assert (
        await client.get("/auth/me", headers={"X-API-Key": "agk_invitee_key"})
    ).status_code == 401


async def test_filter_users_by_email(client):
    r = await client.get("/platform/users?q=owner", headers=OWNER)
    assert [u["email"] for u in r.json()] == ["owner@agentguard.dev"]
