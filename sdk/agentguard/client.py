"""HTTP clients for the AgentGuard backend.

:class:`AgentGuardClient` is synchronous and :class:`AsyncAgentGuardClient` is its
``await``-able twin. They share their configuration, retry policy, and URL building
through :class:`_ClientBase`, so the two cannot drift apart.
"""

from __future__ import annotations

import asyncio
import logging
import os
import random
import time
import uuid
from typing import Any

import httpx

from agentguard.exceptions import AgentGuardError
from agentguard.spool import enqueue, flush
from agentguard.spool import is_empty as spool_is_empty

logger = logging.getLogger("agentguard")

DEFAULT_API_URL = "http://localhost:8000"

# Worth retrying: the server said it was briefly unavailable, or asked us to slow down.
# A 4xx will fail identically next time, so those are surfaced immediately.
RETRY_STATUS = frozenset({408, 429, 500, 502, 503, 504})


def _env_flag(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in ("1", "true", "yes", "on")


class _ClientBase:
    """Configuration, URL building, and retry decisions shared by both clients."""

    def __init__(
        self,
        api_key: str | None = None,
        api_url: str | None = None,
        timeout: float = 10.0,
        spool_enabled: bool | None = None,
        max_retries: int = 2,
        retry_backoff_s: float = 0.25,
    ):
        self.api_key = api_key or os.getenv("AGENTGUARD_API_KEY", "")
        self.api_url = (api_url or os.getenv("AGENTGUARD_API_URL", DEFAULT_API_URL)).rstrip("/")
        self.timeout = timeout
        self.spool_enabled = (
            _env_flag("AGENTGUARD_SPOOL_ENABLED", True) if spool_enabled is None else spool_enabled
        )
        self.max_retries = max(0, max_retries)
        self.retry_backoff_s = retry_backoff_s
        if not self.api_key:
            logger.warning(
                "AgentGuard: no API key set. Set AGENTGUARD_API_KEY or call configure()."
            )

    def _headers(self, idempotency_key: str | None = None) -> dict[str, str]:
        headers = {"X-API-Key": self.api_key, "Content-Type": "application/json"}
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        return headers

    def _url(self, path: str) -> str:
        return f"{self.api_url}{path}"

    def _sleep_for(self, attempt: int) -> float:
        """Exponential backoff with jitter, so retrying clients do not sync up."""
        return self.retry_backoff_s * (2**attempt) * (0.5 + random.random())

    @staticmethod
    def _parse(resp: httpx.Response, method: str, path: str) -> Any:
        if resp.status_code >= 400:
            raise AgentGuardError(f"{method} {path} -> {resp.status_code}: {resp.text}")
        if not resp.content:
            return {}
        return resp.json()


class AgentGuardClient(_ClientBase):
    """Thin sync wrapper over the AgentGuard REST API.

    Network failures during recording are spooled locally (when ``safe``) so
    instrumentation never breaks the host agent. Explicit calls raise on failure.

    Holds a pooled connection, so it is worth keeping one client for the process rather
    than building one per call. Usable as a context manager when you want the socket
    closed deterministically.
    """

    def __init__(self, *args: Any, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self._http = httpx.Client(timeout=self.timeout)

    def __enter__(self) -> AgentGuardClient:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def close(self) -> None:
        self._http.close()

    def _request(
        self,
        method: str,
        path: str,
        *,
        idempotency_key: str | None = None,
        **kwargs: Any,
    ) -> Any:
        url = self._url(path)
        last: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                resp = self._http.request(
                    method, url, headers=self._headers(idempotency_key), **kwargs
                )
            except httpx.HTTPError as exc:
                last = AgentGuardError(f"Request to {url} failed: {exc}")
            else:
                if resp.status_code not in RETRY_STATUS:
                    return self._parse(resp, method, path)
                last = AgentGuardError(f"{method} {path} -> {resp.status_code}: {resp.text}")

            if attempt < self.max_retries:
                time.sleep(self._sleep_for(attempt))

        raise last  # type: ignore[misc]

    # ---- runs ----------------------------------------------------------
    def flush_spool(self) -> int:
        """Send anything queued by an earlier outage. Returns the number accepted."""

        def _try(payload: dict[str, Any]) -> bool:
            # Copy rather than pop: a failed entry goes back on the spool, and it has to
            # keep its idempotency key or the eventual retry would store a duplicate.
            body = {k: v for k, v in payload.items() if k != "_idempotency_key"}
            key = payload.get("_idempotency_key")
            return self._record(body, idempotency_key=key) is not None

        return flush(_try)

    def _record(self, payload: dict[str, Any], *, idempotency_key: str | None) -> Any:
        return self._request(
            "POST", "/runs/record", json=payload, idempotency_key=idempotency_key
        )

    def record_run(
        self,
        payload: dict[str, Any],
        *,
        safe: bool = True,
        idempotency_key: str | None = None,
    ) -> dict[str, Any] | None:
        """Record a run. Spools locally on failure when ``safe`` (default).

        The idempotency key is generated once and reused by every retry and by the spool,
        so a run that is sent twice after a timeout is still only stored once.
        """
        key = idempotency_key or payload.get("idempotency_key") or uuid.uuid4().hex
        try:
            if self.spool_enabled and not spool_is_empty():
                self.flush_spool()
            return self._record(payload, idempotency_key=key)
        except AgentGuardError as exc:
            if not safe:
                raise
            logger.warning("AgentGuard: failed to record run (%s). Spooling.", exc)
            if self.spool_enabled:
                spooled = dict(payload)
                spooled["_idempotency_key"] = key
                enqueue(spooled)
            return None

    def get_run(self, run_id: str) -> dict[str, Any]:
        return self._request("GET", f"/runs/{run_id}")

    def list_runs(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/runs", params=params)

    def replay(
        self,
        run_id: str,
        new_model: str | None = None,
        modifications: dict | None = None,
        *,
        regenerate: bool = False,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/replay",
            json={
                "run_id": run_id,
                "new_model": new_model,
                "modifications": modifications or {},
                "regenerate": regenerate,
            },
        )

    # ---- agents --------------------------------------------------------
    def list_agents(self, **params: Any) -> list[dict[str, Any]]:
        return _items(self._request("GET", "/agents", params=params))

    def create_agent(self, name: str, **fields: Any) -> dict[str, Any]:
        return self._request("POST", "/agents", json={"name": name, **fields})

    # ---- policies ------------------------------------------------------
    def create_policy(self, policy: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/policies", json=policy)

    def list_policies(self, **params: Any) -> list[dict[str, Any]]:
        """Return the policies for this account (the endpoint is paginated)."""
        return _items(self._request("GET", "/policies", params=params))

    def delete_policy(self, policy_id: str) -> dict[str, Any]:
        return self._request("DELETE", f"/policies/{policy_id}")

    def sync_policies(self, policies: list[Any]) -> list[dict[str, Any]]:
        """Register local :class:`~agentguard.policies.Policy` objects on the backend.

        The decorator enforces policies in-process, which cannot cover ``llm_judge``
        (the model lives server-side) and does not apply to runs recorded by anything
        else. Pushing them up makes the same rules apply to every run in the workspace.

        Matches on name, so calling it repeatedly does not pile up duplicates.
        """
        existing = {p.get("name"): p for p in self.list_policies()}
        created = []
        for policy in policies:
            body = policy.to_dict() if hasattr(policy, "to_dict") else dict(policy)
            if body.get("name") in existing:
                continue
            created.append(self.create_policy(body))
        return created

    # ---- account & status ----------------------------------------------
    def usage(self) -> dict[str, Any]:
        """Current plan, runs used against the monthly allowance, and tracked spend."""
        return self._request("GET", "/billing/usage")

    def plans(self) -> list[dict[str, Any]]:
        return _items(self._request("GET", "/billing/plans"))

    def analytics_summary(self) -> dict[str, Any]:
        return self._request("GET", "/analytics/summary")

    def ai_status(self) -> dict[str, Any]:
        return self._request("GET", "/ai/status")

    def whoami(self) -> dict[str, Any]:
        return self._request("GET", "/auth/me")

    def ping(self) -> dict[str, Any]:
        return self._request("GET", "/health")


class AsyncAgentGuardClient(_ClientBase):
    """Async twin of :class:`AgentGuardClient`, for agents already running on asyncio.

    The sync client would block the event loop for the length of the round trip. Every
    method mirrors its sync counterpart.
    """

    def __init__(self, *args: Any, **kwargs: Any):
        super().__init__(*args, **kwargs)
        self._http = httpx.AsyncClient(timeout=self.timeout)

    async def __aenter__(self) -> AsyncAgentGuardClient:
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        await self._http.aclose()

    async def _request(
        self,
        method: str,
        path: str,
        *,
        idempotency_key: str | None = None,
        **kwargs: Any,
    ) -> Any:
        url = self._url(path)
        last: Exception | None = None
        for attempt in range(self.max_retries + 1):
            try:
                resp = await self._http.request(
                    method, url, headers=self._headers(idempotency_key), **kwargs
                )
            except httpx.HTTPError as exc:
                last = AgentGuardError(f"Request to {url} failed: {exc}")
            else:
                if resp.status_code not in RETRY_STATUS:
                    return self._parse(resp, method, path)
                last = AgentGuardError(f"{method} {path} -> {resp.status_code}: {resp.text}")

            if attempt < self.max_retries:
                await asyncio.sleep(self._sleep_for(attempt))

        raise last  # type: ignore[misc]

    async def record_run(
        self,
        payload: dict[str, Any],
        *,
        safe: bool = True,
        idempotency_key: str | None = None,
    ) -> dict[str, Any] | None:
        key = idempotency_key or payload.get("idempotency_key") or uuid.uuid4().hex
        try:
            return await self._request(
                "POST", "/runs/record", json=payload, idempotency_key=key
            )
        except AgentGuardError as exc:
            if not safe:
                raise
            logger.warning("AgentGuard: failed to record run (%s). Spooling.", exc)
            if self.spool_enabled:
                spooled = dict(payload)
                spooled["_idempotency_key"] = key
                enqueue(spooled)
            return None

    async def get_run(self, run_id: str) -> dict[str, Any]:
        return await self._request("GET", f"/runs/{run_id}")

    async def list_runs(self, **params: Any) -> dict[str, Any]:
        return await self._request("GET", "/runs", params=params)

    async def replay(
        self,
        run_id: str,
        new_model: str | None = None,
        modifications: dict | None = None,
        *,
        regenerate: bool = False,
    ) -> dict[str, Any]:
        return await self._request(
            "POST",
            "/replay",
            json={
                "run_id": run_id,
                "new_model": new_model,
                "modifications": modifications or {},
                "regenerate": regenerate,
            },
        )

    async def list_agents(self, **params: Any) -> list[dict[str, Any]]:
        return _items(await self._request("GET", "/agents", params=params))

    async def list_policies(self, **params: Any) -> list[dict[str, Any]]:
        return _items(await self._request("GET", "/policies", params=params))

    async def create_policy(self, policy: dict[str, Any]) -> dict[str, Any]:
        return await self._request("POST", "/policies", json=policy)

    async def usage(self) -> dict[str, Any]:
        return await self._request("GET", "/billing/usage")

    async def analytics_summary(self) -> dict[str, Any]:
        return await self._request("GET", "/analytics/summary")

    async def ai_status(self) -> dict[str, Any]:
        return await self._request("GET", "/ai/status")

    async def whoami(self) -> dict[str, Any]:
        return await self._request("GET", "/auth/me")

    async def ping(self) -> dict[str, Any]:
        return await self._request("GET", "/health")


def _items(response: Any) -> list[dict[str, Any]]:
    """Unwrap a paginated response; some endpoints return a bare list."""
    if isinstance(response, dict):
        return response.get("items", [])
    return response


_default_client: AgentGuardClient | None = None


def configure(
    api_key: str | None = None, api_url: str | None = None, **kwargs: Any
) -> AgentGuardClient:
    """Set the client the decorator and module-level helpers use."""
    global _default_client
    if _default_client is not None:
        _default_client.close()
    _default_client = AgentGuardClient(api_key=api_key, api_url=api_url, **kwargs)
    return _default_client


def get_client() -> AgentGuardClient:
    global _default_client
    if _default_client is None:
        _default_client = AgentGuardClient()
    return _default_client
