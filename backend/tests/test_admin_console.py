"""Platform console: password login, session scoping, and whole-platform analytics.

The theme running through these is separation. The console and the customer dashboard are
different products with different logins, and most of what could go wrong here is one
surface's credential quietly working on the other.
"""

from __future__ import annotations

import pytest
from sqlalchemy import select

import app.db as db_module
from app.models import User
from app.models.base import utcnow
from tests.conftest import ADMIN_PASSWORD, OWNER_API_KEY

pytestmark = pytest.mark.asyncio

ADMIN = "owner@agentguard.dev"
CUSTOMER = "test@agentguard.dev"


async def login(client, email=ADMIN, password=ADMIN_PASSWORD):
    return await client.post(
        "/platform/auth/login", json={"email": email, "password": password}
    )


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}", "X-API-Key": ""}


# ------------------------------------------------------------------------------- login


async def test_admin_signs_in_with_a_password(client):
    r = await login(client)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["token"].startswith("agp_")
    assert body["admin"]["email"] == ADMIN
    assert body["admin"]["is_superuser"] is True
    assert "password" not in r.text.lower() or "must_change_password" in r.text


async def test_console_token_opens_the_console(client):
    token = (await login(client)).json()["token"]
    r = await client.get("/platform/auth/me", headers=bearer(token))
    assert r.status_code == 200
    assert r.json()["email"] == ADMIN
    assert (await client.get("/platform/overview", headers=bearer(token))).status_code == 200


async def test_wrong_password_is_rejected(client):
    r = await login(client, password="not-the-password")
    assert r.status_code == 401
    assert r.json()["error"]["message"] == "Incorrect email or password."


async def test_unknown_email_is_indistinguishable_from_a_wrong_password(client):
    unknown = await login(client, email="nobody@example.com", password="whatever")
    wrong = await login(client, password="wrong-password")
    assert unknown.status_code == wrong.status_code == 401
    assert unknown.json() == wrong.json()


async def test_a_customer_cannot_sign_in_to_the_console(client):
    """Even with a password set, a non-superuser is not a console account."""
    async with db_module.async_session_factory() as session:
        from app.security import hash_secret

        user = (
            await session.execute(select(User).where(User.email == CUSTOMER))
        ).scalar_one()
        user.password_hash = hash_secret("customer-password-1")
        session.add(user)
        await session.commit()

    r = await login(client, email=CUSTOMER, password="customer-password-1")
    assert r.status_code == 401


async def test_deactivated_admin_cannot_sign_in(client, owner_headers):
    async with db_module.async_session_factory() as session:
        admin = (await session.execute(select(User).where(User.email == ADMIN))).scalar_one()
        admin.is_active = False
        session.add(admin)
        await session.commit()
    assert (await login(client)).status_code == 401


# ----------------------------------------------------------------------------- lockout


async def test_repeated_failures_lock_the_account(client):
    for _ in range(5):
        assert (await login(client, password="wrong")).status_code == 401

    # Locked now — even the correct password is refused until it expires.
    r = await login(client)
    assert r.status_code == 429
    assert "Try again in" in r.json()["error"]["message"]


async def test_a_successful_login_clears_the_failure_count(client):
    for _ in range(3):
        await login(client, password="wrong")
    assert (await login(client)).status_code == 200

    async with db_module.async_session_factory() as session:
        admin = (await session.execute(select(User).where(User.email == ADMIN))).scalar_one()
        assert admin.failed_login_attempts == 0
        assert admin.locked_until is None


async def test_lockout_expires(client):
    from datetime import timedelta

    for _ in range(5):
        await login(client, password="wrong")
    async with db_module.async_session_factory() as session:
        admin = (await session.execute(select(User).where(User.email == ADMIN))).scalar_one()
        admin.locked_until = utcnow() - timedelta(seconds=1)
        session.add(admin)
        await session.commit()
    assert (await login(client)).status_code == 200


# ------------------------------------------------------------------- surface separation


async def test_a_dashboard_session_cannot_open_the_console(client):
    """The whole point of the split: one login does not grant the other."""
    from app.services import platform as platform_service

    async with db_module.async_session_factory() as session:
        await platform_service.set_setting(session, platform_service.DEV_MODE_KEY, True)

    code = (
        await client.post("/auth/login/request", json={"email": ADMIN})
    ).json()["dev_code"]
    app_token = (
        await client.post("/auth/login/verify", json={"email": ADMIN, "code": code})
    ).json()["token"]
    assert app_token.startswith("ags_")

    r = await client.get("/platform/overview", headers=bearer(app_token))
    assert r.status_code == 403
    assert "admin password" in r.json()["error"]["message"]


async def test_a_console_session_cannot_read_customer_data(client):
    token = (await login(client)).json()["token"]
    for path in ("/auth/me", "/runs", "/agents", "/analytics/summary"):
        r = await client.get(path, headers=bearer(token))
        assert r.status_code == 401, f"{path} accepted a console token"


async def test_the_owner_api_key_still_works_for_scripts(client):
    """Automation should not need a browser session."""
    r = await client.get("/platform/overview", headers={"X-API-Key": OWNER_API_KEY})
    assert r.status_code == 200


async def test_an_ordinary_api_key_cannot_open_the_console(client):
    r = await client.get("/platform/overview", headers={"X-API-Key": "agk_test_key"})
    assert r.status_code == 403


async def test_console_needs_some_credential(client):
    r = await client.get("/platform/overview", headers={"X-API-Key": ""})
    assert r.status_code == 401


# -------------------------------------------------------------------------- logout etc.


async def test_logout_kills_the_console_session(client):
    token = (await login(client)).json()["token"]
    assert (await client.post("/platform/auth/logout", headers=bearer(token))).status_code == 200
    assert (await client.get("/platform/overview", headers=bearer(token))).status_code == 401


async def test_losing_superuser_kills_the_console_session(client, owner_headers):
    """Demotion has to take effect immediately, not when the token expires."""
    token = (await login(client)).json()["token"]
    async with db_module.async_session_factory() as session:
        admin = (await session.execute(select(User).where(User.email == ADMIN))).scalar_one()
        admin.is_superuser = False
        session.add(admin)
        await session.commit()
    assert (await client.get("/platform/overview", headers=bearer(token))).status_code == 401


# ------------------------------------------------------------------- password rotation


async def test_changing_the_password_works_and_drops_other_sessions(client):
    first = (await login(client)).json()["token"]
    second = (await login(client)).json()["token"]

    r = await client.post(
        "/platform/auth/change-password",
        json={"current_password": ADMIN_PASSWORD, "new_password": "a-brand-new-secret"},
        headers=bearer(second),
    )
    assert r.status_code == 200, r.text
    assert r.json()["must_change_password"] is False

    # The session that made the change survives; the other one does not.
    assert (await client.get("/platform/auth/me", headers=bearer(second))).status_code == 200
    assert (await client.get("/platform/auth/me", headers=bearer(first))).status_code == 401

    assert (await login(client, password=ADMIN_PASSWORD)).status_code == 401
    assert (await login(client, password="a-brand-new-secret")).status_code == 200


async def test_change_password_requires_the_current_one(client, admin_headers):
    r = await client.post(
        "/platform/auth/change-password",
        json={"current_password": "wrong", "new_password": "another-long-secret"},
        headers=admin_headers,
    )
    assert r.status_code == 400
    assert "Current password is incorrect" in r.json()["error"]["message"]


async def test_short_passwords_are_refused(client, admin_headers):
    r = await client.post(
        "/platform/auth/change-password",
        json={"current_password": ADMIN_PASSWORD, "new_password": "short"},
        headers=admin_headers,
    )
    assert r.status_code == 400
    assert "at least" in r.json()["error"]["message"]


async def test_the_shipped_default_cannot_be_chosen_as_a_password(client, admin_headers):
    from app.config import get_settings

    r = await client.post(
        "/platform/auth/change-password",
        json={
            "current_password": ADMIN_PASSWORD,
            "new_password": get_settings().admin_password,
        },
        headers=admin_headers,
    )
    assert r.status_code == 400
    assert "default password" in r.json()["error"]["message"]


async def test_password_is_hashed_at_rest(client):
    async with db_module.async_session_factory() as session:
        admin = (await session.execute(select(User).where(User.email == ADMIN))).scalar_one()
    assert admin.password_hash.startswith("$2")
    assert ADMIN_PASSWORD not in admin.password_hash


async def test_owner_can_set_another_admins_password(client, admin_headers):
    created = (
        await client.post(
            "/platform/users",
            json={"email": "second.admin@example.com", "is_superuser": True},
            headers=admin_headers,
        )
    ).json()
    uid = created["user"]["id"]

    r = await client.post(
        f"/platform/users/{uid}/password",
        json={"password": "issued-by-the-owner-1"},
        headers=admin_headers,
    )
    assert r.status_code == 200

    signed_in = await login(client, email="second.admin@example.com", password="issued-by-the-owner-1")
    assert signed_in.status_code == 200
    # Someone else picked it, so it is temporary by definition.
    assert signed_in.json()["admin"]["must_change_password"] is True


async def test_a_password_cannot_be_given_to_a_customer(client, admin_headers):
    users = (await client.get("/platform/users", headers=admin_headers)).json()
    customer = next(u for u in users if u["email"] == CUSTOMER)
    r = await client.post(
        f"/platform/users/{customer['id']}/password",
        json={"password": "should-not-work-1"},
        headers=admin_headers,
    )
    assert r.status_code == 400
    assert "Make them an admin first" in r.json()["error"]["message"]


# --------------------------------------------------------------------------- analytics


async def test_analytics_reports_the_whole_platform(client, admin_headers):
    r = await client.get("/platform/analytics", headers=admin_headers)
    assert r.status_code == 200, r.text
    body = r.json()

    overview = body["overview"]
    # Four users come from the fixture; the counts are platform-wide, not per-workspace.
    assert overview["total_users"] >= 4
    assert overview["violation_rate"] == 0.0
    assert set(overview) >= {"total_runs", "runs_24h", "violations_24h", "total_cost_usd"}

    assert len(body["growth"]) == 31, "30 days plus today, zero-filled"
    assert body["growth"][-1]["date"] >= body["growth"][0]["date"]

    plan_ids = {p["plan"] for p in body["plans"]}
    assert {"free", "pro", "enterprise"} <= plan_ids
    enterprise = next(p for p in body["plans"] if p["plan"] == "enterprise")
    assert enterprise["mrr_usd"] is None, "per-contract pricing must not be invented"


async def test_analytics_counts_a_real_run(client, admin_headers, auth_headers):
    before = (await client.get("/platform/analytics", headers=admin_headers)).json()
    agent = (
        await client.post("/agents", json={"name": "counted"}, headers=auth_headers)
    ).json()
    recorded = await client.post(
        "/runs/record",
        json={"agent_id": agent["id"], "input": {"q": "hi"}, "output": {"a": "hello"}},
        headers=auth_headers,
    )
    assert recorded.status_code == 201, recorded.text
    after = (await client.get("/platform/analytics", headers=admin_headers)).json()
    assert after["overview"]["total_runs"] == before["overview"]["total_runs"] + 1
    assert after["overview"]["runs_24h"] == before["overview"]["runs_24h"] + 1
    assert after["growth"][-1]["runs"] == before["growth"][-1]["runs"] + 1


async def test_analytics_needs_the_console(client):
    assert (await client.get("/platform/analytics", headers={"X-API-Key": ""})).status_code == 401
    r = await client.get("/platform/analytics", headers={"X-API-Key": "agk_test_key"})
    assert r.status_code == 403


async def test_login_config_is_public(client):
    r = await client.get("/platform/auth/config", headers={"X-API-Key": ""})
    assert r.status_code == 200
    assert r.json()["password_min_length"] >= 12


# --------------------------------------------------------------------------- bootstrap


async def test_bootstrap_sets_the_default_password_and_forces_a_change(client, monkeypatch):
    from app.config import get_settings
    from app.security import bootstrap_admin_password

    settings = get_settings()
    monkeypatch.setattr(settings, "bootstrap_owner", True)
    monkeypatch.setattr(settings, "admin_email", "fresh.admin@example.com")

    async with db_module.async_session_factory() as session:
        admin = await bootstrap_admin_password(session)

    assert admin is not None
    assert admin.is_superuser is True
    assert admin.password_hash
    assert admin.must_change_password is True, "the shipped default must not survive"

    r = await login(client, email="fresh.admin@example.com", password=settings.admin_password)
    assert r.status_code == 200


async def test_bootstrap_refuses_the_default_password_in_production(client, monkeypatch):
    """A password published in a repository is not a password."""
    from app.config import get_settings
    from app.security import bootstrap_admin_password

    settings = get_settings()
    monkeypatch.setattr(settings, "bootstrap_owner", True)
    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setattr(settings, "admin_email", "prod.admin@example.com")

    async with db_module.async_session_factory() as session:
        assert await bootstrap_admin_password(session) is None
        created = (
            await session.execute(select(User).where(User.email == "prod.admin@example.com"))
        ).scalar_one_or_none()

    # No password was set, so there is no known credential to find.
    assert created is None or not created.password_hash


async def test_bootstrap_never_overwrites_an_existing_password(client, monkeypatch):
    """Editing the env file must not be a way to take over a running console."""
    from app.config import get_settings
    from app.security import bootstrap_admin_password

    settings = get_settings()
    monkeypatch.setattr(settings, "bootstrap_owner", True)
    monkeypatch.setattr(settings, "admin_email", ADMIN)

    async with db_module.async_session_factory() as session:
        before = (
            await session.execute(select(User).where(User.email == ADMIN))
        ).scalar_one().password_hash
        await bootstrap_admin_password(session)
        after = (
            await session.execute(select(User).where(User.email == ADMIN))
        ).scalar_one().password_hash

    assert before == after
    assert (await login(client, password=settings.admin_password)).status_code == 401
    assert (await login(client)).status_code == 200
