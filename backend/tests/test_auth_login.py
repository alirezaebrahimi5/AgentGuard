"""Email one-time-code login, session tokens, and dev mode."""

from __future__ import annotations

from datetime import timedelta

import pytest
from sqlalchemy import select

import app.db as db_module
from app.models import AuthSession, LoginCode
from app.models.base import utcnow
from app.services import platform as platform_service

pytestmark = pytest.mark.asyncio

EMAIL = "test@agentguard.dev"


def session_headers(token: str) -> dict[str, str]:
    """Authenticate as a browser would.

    The shared test client sends an API key by default; blanking it proves the session
    token alone is doing the work.
    """
    return {"Authorization": f"Bearer {token}", "X-API-Key": ""}


async def enable_dev_mode(enabled: bool = True) -> None:
    async with db_module.async_session_factory() as session:
        await platform_service.set_setting(session, platform_service.DEV_MODE_KEY, enabled)


async def allow_signup(enabled: bool = True) -> None:
    async with db_module.async_session_factory() as session:
        await platform_service.set_setting(session, platform_service.ALLOW_SIGNUP_KEY, enabled)


async def latest_code_row(email: str = EMAIL) -> LoginCode:
    async with db_module.async_session_factory() as session:
        result = await session.execute(
            select(LoginCode).where(LoginCode.email == email).order_by(LoginCode.created_at.desc())
        )
        return result.scalars().first()


# --------------------------------------------------------------------------- dev mode


async def test_dev_mode_off_hides_the_code(client):
    await enable_dev_mode(False)
    r = await client.post("/auth/login/request", json={"email": EMAIL})
    assert r.status_code == 200
    body = r.json()
    assert body["sent"] is True
    assert body["dev_mode"] is False
    assert body["dev_code"] is None


async def test_dev_mode_on_returns_the_code(client):
    await enable_dev_mode(True)
    r = await client.post("/auth/login/request", json={"email": EMAIL})
    body = r.json()
    assert body["dev_mode"] is True
    assert body["dev_code"] and len(body["dev_code"]) == 6


async def test_auth_config_is_public(client):
    await enable_dev_mode(True)
    await allow_signup(True)
    r = await client.get("/auth/config", headers={"X-API-Key": ""})
    assert r.status_code == 200
    assert r.json() == {"dev_mode": True, "otp_required": True, "allow_signup": True}


async def test_dev_mode_blocked_in_production(client, monkeypatch):
    """Refused unless the operator also opts in with the second switch."""
    from app.config import get_settings

    settings = get_settings()
    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setattr(settings, "allow_dev_mode_in_production", False)
    platform_service.clear_cache()

    r = await client.patch(
        "/platform/settings", json={"dev_mode": True}, headers={"X-API-Key": "agk_owner_key"}
    )
    assert r.status_code == 400
    assert "production" in r.json()["error"]["message"].lower()


async def test_dev_mode_ignored_when_environment_forbids_it(client, monkeypatch):
    """A database flag carried over from staging must not bypass auth in production."""
    from app.config import get_settings

    await enable_dev_mode(True)
    settings = get_settings()
    monkeypatch.setattr(settings, "environment", "production")
    monkeypatch.setattr(settings, "allow_dev_mode_in_production", False)
    platform_service.clear_cache()

    r = await client.post("/auth/login/request", json={"email": EMAIL})
    assert r.json()["dev_mode"] is False
    assert r.json()["dev_code"] is None


# --------------------------------------------------------------------------- login flow


async def test_full_login_flow_mints_a_working_session(client):
    await enable_dev_mode(True)
    requested = (await client.post("/auth/login/request", json={"email": EMAIL})).json()

    verified = await client.post(
        "/auth/login/verify", json={"email": EMAIL, "code": requested["dev_code"]}
    )
    assert verified.status_code == 200
    body = verified.json()
    assert body["token"].startswith("ags_")
    assert body["user"]["email"] == EMAIL
    assert body["user"]["plan"] == "free"

    me = await client.get("/auth/me", headers=session_headers(body["token"]))
    assert me.status_code == 200
    assert me.json()["email"] == EMAIL


async def test_login_records_last_login_and_audit(client):
    await enable_dev_mode(True)
    code = (await client.post("/auth/login/request", json={"email": EMAIL})).json()["dev_code"]
    token = (
        await client.post("/auth/login/verify", json={"email": EMAIL, "code": code})
    ).json()["token"]

    me = await client.get("/auth/me", headers=session_headers(token))
    assert me.json()["last_login_at"] is not None

    audit = await client.get("/audit?action=auth.login")
    assert audit.json()["total"] >= 1


async def test_wrong_code_is_rejected_and_counted(client):
    await enable_dev_mode(True)
    await client.post("/auth/login/request", json={"email": EMAIL})

    r = await client.post("/auth/login/verify", json={"email": EMAIL, "code": "000000"})
    assert r.status_code == 401

    row = await latest_code_row()
    assert row.attempts == 1
    assert row.consumed_at is None


async def test_code_is_single_use(client):
    await enable_dev_mode(True)
    code = (await client.post("/auth/login/request", json={"email": EMAIL})).json()["dev_code"]

    first = await client.post("/auth/login/verify", json={"email": EMAIL, "code": code})
    assert first.status_code == 200
    replay = await client.post("/auth/login/verify", json={"email": EMAIL, "code": code})
    assert replay.status_code == 401


async def test_attempts_are_capped(client):
    await enable_dev_mode(True)
    code = (await client.post("/auth/login/request", json={"email": EMAIL})).json()["dev_code"]

    for _ in range(5):
        await client.post("/auth/login/verify", json={"email": EMAIL, "code": "111111"})

    blocked = await client.post("/auth/login/verify", json={"email": EMAIL, "code": code})
    assert blocked.status_code == 429


async def test_expired_code_is_rejected(client):
    await enable_dev_mode(True)
    code = (await client.post("/auth/login/request", json={"email": EMAIL})).json()["dev_code"]

    async with db_module.async_session_factory() as session:
        row = (
            await session.execute(select(LoginCode).where(LoginCode.email == EMAIL))
        ).scalars().first()
        row.expires_at = utcnow() - timedelta(minutes=1)
        session.add(row)
        await session.commit()

    r = await client.post("/auth/login/verify", json={"email": EMAIL, "code": code})
    assert r.status_code == 401


async def test_code_is_hashed_at_rest(client):
    await enable_dev_mode(True)
    code = (await client.post("/auth/login/request", json={"email": EMAIL})).json()["dev_code"]
    row = await latest_code_row()
    assert code not in row.code_hash
    assert row.code_hash.startswith("$2")


async def test_unknown_email_is_refused_when_signup_is_closed(client):
    """Invite-only: the request still succeeds, so nothing is enumerable, but verify does not."""
    await enable_dev_mode(True)
    await allow_signup(False)
    body = (
        await client.post("/auth/login/request", json={"email": "nobody@example.com"})
    ).json()
    assert body["sent"] is True
    assert body["dev_code"]

    r = await client.post(
        "/auth/login/verify", json={"email": "nobody@example.com", "code": body["dev_code"]}
    )
    assert r.status_code == 403
    assert "sign-up is closed" in r.json()["error"]["message"]


async def test_disabled_user_cannot_sign_in(client):
    await enable_dev_mode(True)
    await client.patch(
        f"/platform/users/{await user_id_for(EMAIL)}",
        json={"is_active": False},
        headers={"X-API-Key": "agk_owner_key"},
    )
    code = (await client.post("/auth/login/request", json={"email": EMAIL})).json()["dev_code"]
    r = await client.post("/auth/login/verify", json={"email": EMAIL, "code": code})
    assert r.status_code == 403


async def user_id_for(email: str) -> str:
    from app.models import User

    async with db_module.async_session_factory() as session:
        row = (await session.execute(select(User).where(User.email == email))).scalar_one()
        return row.id


# --------------------------------------------------------------------------- sessions


async def test_logout_revokes_the_session(client):
    await enable_dev_mode(True)
    code = (await client.post("/auth/login/request", json={"email": EMAIL})).json()["dev_code"]
    token = (
        await client.post("/auth/login/verify", json={"email": EMAIL, "code": code})
    ).json()["token"]
    headers = session_headers(token)

    assert (await client.post("/auth/logout", headers=headers)).json() == {"revoked": True}
    assert (await client.get("/auth/me", headers=headers)).status_code == 401


async def test_session_token_is_hashed_at_rest(client):
    await enable_dev_mode(True)
    code = (await client.post("/auth/login/request", json={"email": EMAIL})).json()["dev_code"]
    token = (
        await client.post("/auth/login/verify", json={"email": EMAIL, "code": code})
    ).json()["token"]

    async with db_module.async_session_factory() as session:
        rows = (await session.execute(select(AuthSession))).scalars().all()
    assert rows
    assert all(token not in row.token_hash for row in rows)


async def test_expired_session_is_rejected(client):
    await enable_dev_mode(True)
    code = (await client.post("/auth/login/request", json={"email": EMAIL})).json()["dev_code"]
    token = (
        await client.post("/auth/login/verify", json={"email": EMAIL, "code": code})
    ).json()["token"]

    async with db_module.async_session_factory() as session:
        row = (await session.execute(select(AuthSession))).scalars().first()
        row.expires_at = utcnow() - timedelta(hours=1)
        session.add(row)
        await session.commit()

    r = await client.get("/auth/me", headers=session_headers(token))
    assert r.status_code == 401


async def test_garbage_session_token_is_rejected(client):
    r = await client.get("/auth/me", headers=session_headers("ags_not_a_real_token"))
    assert r.status_code == 401


async def test_api_keys_still_work_for_the_sdk(client, auth_headers):
    """Forcing OTP for humans must not break machine credentials."""
    r = await client.get("/auth/me", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["email"] == EMAIL


async def test_disabling_a_user_kills_their_sessions(client):
    await enable_dev_mode(True)
    code = (await client.post("/auth/login/request", json={"email": EMAIL})).json()["dev_code"]
    token = (
        await client.post("/auth/login/verify", json={"email": EMAIL, "code": code})
    ).json()["token"]

    await client.patch(
        f"/platform/users/{await user_id_for(EMAIL)}",
        json={"is_active": False},
        headers={"X-API-Key": "agk_owner_key"},
    )
    r = await client.get("/auth/me", headers=session_headers(token))
    assert r.status_code == 401


# --------------------------------------------------------------- no user enumeration


async def test_request_response_is_identical_for_known_and_unknown_emails(client):
    """The body must not answer 'does this account exist?' in any field."""
    await enable_dev_mode(False)
    known = (await client.post("/auth/login/request", json={"email": EMAIL})).json()
    unknown = (
        await client.post("/auth/login/request", json={"email": "ghost@example.com"})
    ).json()

    assert known.keys() == unknown.keys()
    assert {k: v for k, v in known.items() if k != "email"} == {
        k: v for k, v in unknown.items() if k != "email"
    }


async def test_disabled_account_looks_like_an_unknown_one(client):
    await enable_dev_mode(False)
    await client.patch(
        f"/platform/users/{await user_id_for('viewer@agentguard.dev')}",
        json={"is_active": False},
        headers={"X-API-Key": "agk_owner_key"},
    )
    disabled = (
        await client.post("/auth/login/request", json={"email": "viewer@agentguard.dev"})
    ).json()
    unknown = (
        await client.post("/auth/login/request", json={"email": "ghost@example.com"})
    ).json()
    assert {k: v for k, v in disabled.items() if k != "email"} == {
        k: v for k, v in unknown.items() if k != "email"
    }


# --------------------------------------------------------------------------- races


async def test_concurrent_verify_mints_exactly_one_session(client):
    """Two requests carrying the same code must not both get a token."""
    import asyncio

    from app.models import AuthSession as SessionModel

    await enable_dev_mode(True)
    code = (await client.post("/auth/login/request", json={"email": EMAIL})).json()["dev_code"]

    payload = {"email": EMAIL, "code": code}
    results = await asyncio.gather(
        *(client.post("/auth/login/verify", json=payload) for _ in range(5))
    )
    statuses = sorted(r.status_code for r in results)
    assert statuses.count(200) == 1, statuses
    assert set(statuses) == {200, 401}, statuses

    async with db_module.async_session_factory() as session:
        sessions = (await session.execute(select(SessionModel))).scalars().all()
    assert len(sessions) == 1


# ------------------------------------------------------------------------ self-signup


NEWCOMER = "newcomer@example.com"


async def test_verifying_a_code_creates_the_account(client):
    """A verified mailbox is the whole identity check, so the account appears on first login."""
    await enable_dev_mode(True)
    await allow_signup(True)

    code = (await client.post("/auth/login/request", json={"email": NEWCOMER})).json()["dev_code"]
    r = await client.post("/auth/login/verify", json={"email": NEWCOMER, "code": code})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["created"] is True
    assert body["user"]["email"] == NEWCOMER
    assert body["user"]["is_superuser"] is False
    assert body["user"]["plan"] == "free"
    # A self-served account is a real one: personal workspace, admin of it, usable token.
    assert body["user"]["workspace_id"]
    assert body["user"]["role"] == "admin"
    me = await client.get("/auth/me", headers=session_headers(body["token"]))
    assert me.status_code == 200
    assert me.json()["email"] == NEWCOMER


async def test_second_login_does_not_recreate_the_account(client):
    await enable_dev_mode(True)
    await allow_signup(True)

    first = (await client.post("/auth/login/request", json={"email": NEWCOMER})).json()["dev_code"]
    created = (
        await client.post("/auth/login/verify", json={"email": NEWCOMER, "code": first})
    ).json()
    assert created["created"] is True

    # No cooldown to wait out: the first code was consumed by the successful verify.
    second = (await client.post("/auth/login/request", json={"email": NEWCOMER})).json()["dev_code"]
    again = (
        await client.post("/auth/login/verify", json={"email": NEWCOMER, "code": second})
    ).json()
    assert again["created"] is False
    assert again["user"]["id"] == created["user"]["id"]


async def test_signup_never_resurrects_a_deactivated_account(client):
    """Disabling a user must not be undone by them simply signing in again."""
    await enable_dev_mode(True)
    await allow_signup(True)
    await client.patch(
        f"/platform/users/{await user_id_for(EMAIL)}",
        json={"is_active": False},
        headers={"X-API-Key": "agk_owner_key"},
    )

    code = (await client.post("/auth/login/request", json={"email": EMAIL})).json()["dev_code"]
    r = await client.post("/auth/login/verify", json={"email": EMAIL, "code": code})
    assert r.status_code == 403
    assert "deactivated" in r.json()["error"]["message"]


async def test_owner_can_close_signup_from_the_console(client):
    owner = {"X-API-Key": "agk_owner_key"}
    r = await client.patch("/platform/settings", json={"allow_signup": False}, headers=owner)
    assert r.status_code == 200
    assert r.json()["allow_signup"] is False

    await enable_dev_mode(True)
    code = (await client.post("/auth/login/request", json={"email": NEWCOMER})).json()["dev_code"]
    assert (
        await client.post("/auth/login/verify", json={"email": NEWCOMER, "code": code})
    ).status_code == 403

    r = await client.patch("/platform/settings", json={"allow_signup": True}, headers=owner)
    assert r.json()["allow_signup"] is True


async def test_toggling_one_switch_leaves_the_other_alone(client):
    """PATCH is partial: setting allow_signup must not silently clear dev mode."""
    owner = {"X-API-Key": "agk_owner_key"}
    await client.patch("/platform/settings", json={"dev_mode": True}, headers=owner)
    body = (
        await client.patch("/platform/settings", json={"allow_signup": False}, headers=owner)
    ).json()
    assert body["dev_mode"] is True
    assert body["allow_signup"] is False
