"""HTTP client for the AgentGuard backend."""

from __future__ import annotations

import logging
import os
import uuid
from typing import Any

import httpx

from agentguard.exceptions import AgentGuardError
from agentguard.spool import enqueue, flush

logger = logging.getLogger("agentguard")

DEFAULT_API_URL = "http://localhost:8000"


class AgentGuardClient:
    """Thin sync wrapper over the AgentGuard REST API.

    Network failures during recording are spooled locally (when ``safe``) so
    instrumentation never breaks the host agent. Explicit calls raise on failure.
    """

    def __init__(
        self,
        api_key: str | None = None,
        api_url: str | None = None,
        timeout: float = 10.0,
        spool_enabled: bool | None = None,
    ):
        self.api_key = api_key or os.getenv("AGENTGUARD_API_KEY", "")
        self.api_url = (api_url or os.getenv("AGENTGUARD_API_URL", DEFAULT_API_URL)).rstrip("/")
        self.timeout = timeout
        env_spool = os.getenv("AGENTGUARD_SPOOL_ENABLED", "true").lower() in ("1", "true", "yes")
        self.spool_enabled = env_spool if spool_enabled is None else spool_enabled
        if not self.api_key:
            logger.warning(
                "AgentGuard: no API key set. Set AGENTGUARD_API_KEY or call configure()."
            )

    def _headers(self, idempotency_key: str | None = None) -> dict[str, str]:
        headers = {"X-API-Key": self.api_key, "Content-Type": "application/json"}
        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key
        return headers

    def _request(
        self,
        method: str,
        path: str,
        *,
        idempotency_key: str | None = None,
        **kwargs: Any,
    ) -> dict[str, Any]:
        url = f"{self.api_url}{path}"
        try:
            resp = httpx.request(
                method,
                url,
                headers=self._headers(idempotency_key),
                timeout=self.timeout,
                **kwargs,
            )
        except httpx.HTTPError as exc:
            raise AgentGuardError(f"Request to {url} failed: {exc}") from exc
        if resp.status_code >= 400:
            raise AgentGuardError(f"{method} {path} -> {resp.status_code}: {resp.text}")
        return resp.json()

    def flush_spool(self) -> int:
        def _try(payload: dict[str, Any]) -> bool:
            key = payload.pop("_idempotency_key", None)
            result = self.record_run(payload, safe=False, idempotency_key=key)
            return result is not None

        return flush(_try)

    def record_run(
        self,
        payload: dict[str, Any],
        *,
        safe: bool = True,
        idempotency_key: str | None = None,
    ) -> dict[str, Any] | None:
        """Record a run. Spools locally on failure when ``safe`` (default)."""
        key = idempotency_key or payload.get("idempotency_key") or uuid.uuid4().hex
        try:
            self.flush_spool()
            return self._request("POST", "/runs/record", json=payload, idempotency_key=key)
        except AgentGuardError as exc:
            if safe:
                logger.warning("AgentGuard: failed to record run (%s). Spooling.", exc)
                if self.spool_enabled:
                    spooled = dict(payload)
                    spooled["_idempotency_key"] = key
                    enqueue(spooled)
                return None
            raise

    def get_run(self, run_id: str) -> dict[str, Any]:
        return self._request("GET", f"/runs/{run_id}")

    def list_runs(self, **params: Any) -> dict[str, Any]:
        return self._request("GET", "/runs", params=params)

    def replay(self, run_id: str, new_model: str | None = None, modifications: dict | None = None):
        payload = {"run_id": run_id, "new_model": new_model, "modifications": modifications or {}}
        return self._request("POST", "/replay", json=payload)

    def create_policy(self, policy: dict[str, Any]) -> dict[str, Any]:
        return self._request("POST", "/policies", json=policy)

    def list_policies(self) -> list[dict[str, Any]]:
        return self._request("GET", "/policies")  # type: ignore[return-value]

    def ping(self) -> dict[str, Any]:
        return self._request("GET", "/health")


_default_client: AgentGuardClient | None = None


def configure(api_key: str | None = None, api_url: str | None = None, **kwargs: Any) -> AgentGuardClient:
    global _default_client
    _default_client = AgentGuardClient(api_key=api_key, api_url=api_url, **kwargs)
    return _default_client


def get_client() -> AgentGuardClient:
    global _default_client
    if _default_client is None:
        _default_client = AgentGuardClient()
    return _default_client
