"""Buying a plan, and the fence around the simulated gateway.

The gateway hands out paid plans for free, so most of what matters here is that it is
unreachable unless dev mode is on, and that one simulated payment can only be spent once.
"""

from __future__ import annotations

import pytest

import app.db as db_module
from app.services import platform as platform_service

pytestmark = pytest.mark.asyncio


async def set_dev_mode(on: bool) -> None:
    async with db_module.async_session_factory() as session:
        await platform_service.set_setting(session, platform_service.DEV_MODE_KEY, on)


async def buy(client, plan="pro"):
    return await client.post("/billing/checkout", json={"plan_id": plan})


# -------------------------------------------------------------------------- discovery


async def test_usage_reports_the_current_plan(client):
    r = await client.get("/billing/usage")
    assert r.status_code == 200
    body = r.json()
    assert body["plan"] == "free"
    assert body["plan_name"] == "Free"
    assert body["runs_quota"] == 1000


async def test_usage_says_buying_is_impossible_when_nothing_is_configured(client):
    await set_dev_mode(False)
    body = (await client.get("/billing/usage")).json()
    assert body["checkout_method"] == "none"
    assert body["can_upgrade"] is False


async def test_usage_offers_the_simulated_gateway_in_dev_mode(client):
    await set_dev_mode(True)
    body = (await client.get("/billing/usage")).json()
    assert body["checkout_method"] == "mock"
    assert body["can_upgrade"] is True


# ----------------------------------------------------------------------------- fencing


async def test_checkout_refuses_when_no_gateway_exists(client):
    await set_dev_mode(False)
    body = (await buy(client)).json()
    assert body["checkout_url"] is None
    assert body["mock"] is False
    assert "No payment gateway" in body["message"]


async def test_completing_needs_dev_mode_even_if_the_checkout_was_opened_with_it(client):
    """Turning dev mode off mid-flow must stop the purchase, not just hide the button."""
    await set_dev_mode(True)
    checkout_id = (await buy(client)).json()["session_id"]

    await set_dev_mode(False)
    r = await client.post(f"/billing/checkout/{checkout_id}/complete")
    assert r.status_code == 403
    assert "dev mode" in r.json()["error"]["message"]

    assert (await client.get("/billing/usage")).json()["plan"] == "free"


async def test_free_and_enterprise_are_not_bought_from_a_button(client):
    await set_dev_mode(True)
    for plan in ("free", "enterprise"):
        r = await buy(client, plan)
        assert r.status_code == 400, plan
        assert "not bought by checkout" in r.json()["error"]["message"]


async def test_unknown_plans_are_rejected(client):
    await set_dev_mode(True)
    r = await buy(client, "platinum")
    assert r.status_code == 404


# ------------------------------------------------------------------------ happy path


async def test_buying_pro_upgrades_the_workspace(client):
    await set_dev_mode(True)

    started = (await buy(client)).json()
    assert started["mock"] is True
    assert started["checkout_url"].endswith(started["session_id"])
    assert "No card is charged" in started["message"]

    # Nothing changes until the payment is completed.
    assert (await client.get("/billing/usage")).json()["plan"] == "free"

    detail = (await client.get(f"/billing/checkout/{started['session_id']}")).json()
    assert detail["plan_name"] == "Pro"
    assert detail["amount_usd"] == 49
    assert detail["status"] == "pending"

    paid = await client.post(f"/billing/checkout/{started['session_id']}/complete")
    assert paid.status_code == 200, paid.text
    assert paid.json()["plan"] == "pro"
    assert paid.json()["previous_plan"] == "free"

    after = (await client.get("/billing/usage")).json()
    assert after["plan"] == "pro"
    assert after["runs_quota"] == 50000


async def test_a_payment_cannot_be_spent_twice(client):
    await set_dev_mode(True)
    checkout_id = (await buy(client)).json()["session_id"]
    assert (await client.post(f"/billing/checkout/{checkout_id}/complete")).status_code == 200

    again = await client.post(f"/billing/checkout/{checkout_id}/complete")
    assert again.status_code == 409
    assert "already paid" in again.json()["error"]["message"]


async def test_a_cancelled_checkout_cannot_be_paid(client):
    await set_dev_mode(True)
    checkout_id = (await buy(client)).json()["session_id"]
    assert (await client.post(f"/billing/checkout/{checkout_id}/cancel")).status_code == 200

    r = await client.post(f"/billing/checkout/{checkout_id}/complete")
    assert r.status_code == 409
    assert (await client.get("/billing/usage")).json()["plan"] == "free"


async def test_an_expired_checkout_is_refused(client):
    from datetime import timedelta

    from sqlalchemy import select

    from app.models import MockCheckout
    from app.models.base import utcnow

    await set_dev_mode(True)
    checkout_id = (await buy(client)).json()["session_id"]

    async with db_module.async_session_factory() as session:
        record = (
            await session.execute(select(MockCheckout).where(MockCheckout.id == checkout_id))
        ).scalar_one()
        record.created_at = utcnow() - timedelta(hours=2)
        session.add(record)
        await session.commit()

    r = await client.post(f"/billing/checkout/{checkout_id}/complete")
    assert r.status_code == 410
    assert (await client.get("/billing/usage")).json()["plan"] == "free"


async def test_downgrading_returns_to_free(client):
    await set_dev_mode(True)
    checkout_id = (await buy(client)).json()["session_id"]
    await client.post(f"/billing/checkout/{checkout_id}/complete")
    assert (await client.get("/billing/usage")).json()["plan"] == "pro"

    r = await client.post("/billing/downgrade")
    assert r.status_code == 200
    assert r.json() == {"plan": "free", "previous_plan": "pro"}
    assert (await client.get("/billing/usage")).json()["plan"] == "free"


async def test_downgrading_also_needs_a_gateway(client):
    """Otherwise a Stripe subscription would keep charging after the quota dropped."""
    await set_dev_mode(False)
    assert (await client.post("/billing/downgrade")).status_code == 403


# ------------------------------------------------------------------------- separation


async def test_a_checkout_belongs_to_one_account(client):
    await set_dev_mode(True)
    checkout_id = (await buy(client)).json()["session_id"]

    other = {"X-API-Key": "agk_viewer_key"}
    # Indistinguishable from a checkout that does not exist, so ids cannot be probed.
    assert (await client.get(f"/billing/checkout/{checkout_id}", headers=other)).status_code == 404
    assert (
        await client.post(f"/billing/checkout/{checkout_id}/complete", headers=other)
    ).status_code == 404

    assert (await client.get("/billing/usage")).json()["plan"] == "free"


async def test_a_pending_checkout_is_offered_back(client):
    await set_dev_mode(True)
    checkout_id = (await buy(client)).json()["session_id"]
    assert (await client.get("/billing/usage")).json()["pending_checkout_id"] == checkout_id

    await client.post(f"/billing/checkout/{checkout_id}/complete")
    assert (await client.get("/billing/usage")).json()["pending_checkout_id"] is None


async def test_the_purchase_is_written_to_the_audit_log(client):
    await set_dev_mode(True)
    checkout_id = (await buy(client)).json()["session_id"]
    await client.post(f"/billing/checkout/{checkout_id}/complete")

    entries = (await client.get("/audit")).json()["items"]
    actions = {e["action"] for e in entries}
    assert "billing.checkout_started" in actions
    assert "billing.plan_changed" in actions
