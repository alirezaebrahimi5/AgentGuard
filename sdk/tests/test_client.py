"""Client behaviour: retries, spooling, idempotency, and connection lifetime."""

from __future__ import annotations

import httpx
import pytest
from agentguard.client import AgentGuardClient, AsyncAgentGuardClient
from agentguard.exceptions import AgentGuardError


def make_client(handler, **kwargs) -> AgentGuardClient:
    client = AgentGuardClient(api_key="k", api_url="http://test", retry_backoff_s=0, **kwargs)
    client._http = httpx.Client(transport=httpx.MockTransport(handler))
    return client


def make_async_client(handler, **kwargs) -> AsyncAgentGuardClient:
    client = AsyncAgentGuardClient(
        api_key="k", api_url="http://test", retry_backoff_s=0, **kwargs
    )
    client._http = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    return client


def test_retries_transient_server_error_then_succeeds():
    calls = []

    def handler(request):
        calls.append(request)
        if len(calls) < 3:
            return httpx.Response(503, text="unavailable")
        return httpx.Response(200, json={"ok": True})

    client = make_client(handler, spool_enabled=False)
    assert client.ping() == {"ok": True}
    assert len(calls) == 3


def test_gives_up_after_max_retries():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(502, text="bad gateway")

    client = make_client(handler, max_retries=2, spool_enabled=False)
    with pytest.raises(AgentGuardError, match="502"):
        client.ping()
    assert len(calls) == 3  # the original attempt plus two retries


def test_client_errors_are_not_retried():
    """A 400 or 401 will fail the same way next time; retrying just wastes the timeout."""
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(401, text="bad key")

    client = make_client(handler, spool_enabled=False)
    with pytest.raises(AgentGuardError, match="401"):
        client.ping()
    assert len(calls) == 1


def test_record_run_sends_idempotency_key_and_reuses_it_across_retries():
    keys = []

    def handler(request):
        keys.append(request.headers.get("idempotency-key"))
        if len(keys) < 2:
            return httpx.Response(500, text="boom")
        return httpx.Response(200, json={"run": {"id": "r1"}})

    client = make_client(handler, spool_enabled=False)
    client.record_run({"agent_name": "a"}, safe=False)
    assert len(keys) == 2
    assert keys[0] and keys[0] == keys[1]


def test_record_run_spools_on_failure_and_replays_it_later(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENTGUARD_SPOOL_PATH", str(tmp_path / "spool.jsonl"))
    from agentguard import spool

    down = make_client(lambda r: httpx.Response(503, text="down"), max_retries=0)
    assert down.record_run({"agent_name": "a"}) is None

    queued = spool.pending()
    assert len(queued) == 1
    spooled_key = queued[0]["_idempotency_key"]

    seen = []

    def up(request):
        seen.append((request.url.path, request.headers.get("idempotency-key")))
        return httpx.Response(200, json={"run": {"id": "r1"}})

    client = make_client(up)
    client.record_run({"agent_name": "b"})

    # The queued run went first, carrying the key it was spooled with.
    assert seen[0][1] == spooled_key
    assert len(seen) == 2
    assert spool.pending() == []


def test_spooled_payload_keeps_its_key_when_the_replay_also_fails(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENTGUARD_SPOOL_PATH", str(tmp_path / "spool.jsonl"))
    from agentguard import spool

    down = make_client(lambda r: httpx.Response(503, text="down"), max_retries=0)
    down.record_run({"agent_name": "a"})
    first_key = spool.pending()[0]["_idempotency_key"]

    down.record_run({"agent_name": "b"})
    still_queued = spool.pending()

    assert len(still_queued) == 2
    assert still_queued[0]["_idempotency_key"] == first_key
    assert all("_idempotency_key" in row for row in still_queued)


def test_record_run_raises_when_not_safe():
    client = make_client(lambda r: httpx.Response(500, text="boom"), max_retries=0)
    with pytest.raises(AgentGuardError):
        client.record_run({"agent_name": "a"}, safe=False)


def test_list_policies_unwraps_a_paginated_response():
    client = make_client(
        lambda r: httpx.Response(200, json={"items": [{"id": "p1"}], "total": 1}),
        spool_enabled=False,
    )
    assert client.list_policies() == [{"id": "p1"}]


def test_list_policies_accepts_a_bare_list():
    client = make_client(lambda r: httpx.Response(200, json=[{"id": "p1"}]), spool_enabled=False)
    assert client.list_policies() == [{"id": "p1"}]


def test_sync_policies_skips_ones_already_registered():
    from agentguard import Policy

    posted = []

    def handler(request):
        if request.method == "GET":
            return httpx.Response(200, json={"items": [{"name": "Block PII"}]})
        posted.append(request)
        return httpx.Response(201, json={"id": "p2"})

    client = make_client(handler, spool_enabled=False)
    created = client.sync_policies([Policy.no_pii(), Policy.max_tool_calls(5)])

    assert len(created) == 1  # only the one that was missing
    assert len(posted) == 1


def test_empty_response_body_is_tolerated():
    client = make_client(lambda r: httpx.Response(204), spool_enabled=False)
    assert client.delete_policy("p1") == {}


def test_client_works_as_a_context_manager():
    with make_client(lambda r: httpx.Response(200, json={"ok": True}), spool_enabled=False) as c:
        assert c.ping() == {"ok": True}
    assert c._http.is_closed


def test_client_reuses_one_connection_pool():
    client = make_client(lambda r: httpx.Response(200, json={}), spool_enabled=False)
    before = client._http
    client.ping()
    client.ping()
    assert client._http is before


async def test_async_client_records_and_retries():
    calls = []

    def handler(request):
        calls.append(request)
        if len(calls) < 2:
            return httpx.Response(503, text="down")
        return httpx.Response(200, json={"run": {"id": "r1"}})

    client = make_async_client(handler, spool_enabled=False)
    result = await client.record_run({"agent_name": "a"}, safe=False)
    assert result == {"run": {"id": "r1"}}
    assert len(calls) == 2
    await client.aclose()


async def test_async_client_context_manager_closes():
    client = make_async_client(lambda r: httpx.Response(200, json={"ok": True}))
    async with client as c:
        assert await c.ping() == {"ok": True}
    assert client._http.is_closed
