"""REST client for the AgentGuard Admin Console."""

from __future__ import annotations

from typing import Any

import requests


class ApiError(Exception):
    pass


class AdminApi:
    def __init__(self, base_url: str, api_key: str, timeout: float = 30.0):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.timeout = timeout

    def _headers(self) -> dict[str, str]:
        return {"X-API-Key": self.api_key, "Content-Type": "application/json"}

    def _req(self, method: str, path: str, **kwargs: Any) -> Any:
        try:
            resp = requests.request(
                method,
                f"{self.base_url}{path}",
                headers=self._headers(),
                timeout=self.timeout,
                **kwargs,
            )
        except requests.RequestException as exc:
            raise ApiError(f"Could not reach API at {self.base_url}: {exc}") from exc
        if resp.status_code >= 400:
            try:
                detail = resp.json().get("error", {}).get("message", resp.text)
            except Exception:
                detail = resp.text
            raise ApiError(f"{resp.status_code}: {detail}")
        return resp.json() if resp.content else {}

    # -- health / auth --
    def health(self) -> dict:
        return self._req("GET", "/health")

    def ready(self) -> dict:
        return self._req("GET", "/ready")

    def me(self) -> dict:
        return self._req("GET", "/auth/me")

    # -- admin --
    def admin_stats(self) -> dict:
        return self._req("GET", "/admin/stats")

    def seed_mock(self, runs: int = 200, force: bool = False) -> dict:
        return self._req("POST", f"/admin/seed?runs={runs}&force={'true' if force else 'false'}")

    def clear_mock(self) -> dict:
        return self._req("DELETE", "/admin/seed")

    # -- analytics --
    def analytics_summary(self) -> dict:
        return self._req("GET", "/analytics/summary")

    def timeseries(self, days: int = 30) -> list:
        return self._req("GET", f"/analytics/timeseries?days={days}")

    def violations_by_type(self) -> list:
        return self._req("GET", "/analytics/violations-by-type")

    def agent_risk(self) -> list:
        return self._req("GET", "/analytics/agent-risk")

    # -- workspace / team --
    def workspace(self) -> dict:
        return self._req("GET", "/workspace")

    def members(self) -> list:
        return self._req("GET", "/workspace/members")

    def roles(self) -> list:
        return self._req("GET", "/workspace/roles")

    # -- billing --
    def billing_plans(self) -> list:
        return self._req("GET", "/billing/plans")

    def billing_usage(self) -> dict:
        return self._req("GET", "/billing/usage")

    # -- agents / runs --
    def agents(self, limit: int = 200, offset: int = 0, search: str | None = None) -> dict:
        params: dict[str, object] = {"limit": limit, "offset": offset}
        if search:
            params["search"] = search
        return self._req("GET", "/agents", params=params)

    def runs(self, **params) -> dict:
        clean = {k: v for k, v in params.items() if v not in (None, "", False)}
        return self._req("GET", "/runs", params=clean)

    def run(self, run_id: str) -> dict:
        return self._req("GET", f"/runs/{run_id}")

    def run_evaluations(self, run_id: str) -> list:
        return self._req("GET", f"/runs/{run_id}/evaluations")

    def run_comments(self, run_id: str, limit: int = 50, offset: int = 0) -> dict:
        return self._req("GET", f"/runs/{run_id}/comments", params={"limit": limit, "offset": offset})

    # -- policies --
    def policies(self, limit: int = 50, offset: int = 0) -> dict:
        return self._req("GET", "/policies", params={"limit": limit, "offset": offset})

    def policy_versions(self, policy_id: str) -> list:
        return self._req("GET", f"/policies/{policy_id}/versions")

    def update_policy(self, policy_id: str, changes: dict) -> dict:
        return self._req("PATCH", f"/policies/{policy_id}", json=changes)

    def delete_policy(self, policy_id: str) -> dict:
        return self._req("DELETE", f"/policies/{policy_id}")

    def policy_templates(self) -> list:
        return self._req("GET", "/policies/templates")

    def create_from_template(self, template_id: str, name: str | None = None) -> dict:
        return self._req("POST", "/policies/from-template", json={"template_id": template_id, "name": name})

    # -- notifications --
    def channels(self, limit: int = 100, offset: int = 0) -> dict:
        return self._req("GET", "/notifications/channels", params={"limit": limit, "offset": offset})

    def create_channel(self, payload: dict) -> dict:
        return self._req("POST", "/notifications/channels", json=payload)

    def test_channel(self, channel_id: str) -> dict:
        return self._req("POST", f"/notifications/channels/{channel_id}/test")

    def delete_channel(self, channel_id: str) -> dict:
        return self._req("DELETE", f"/notifications/channels/{channel_id}")

    # -- audit --
    def audit_logs(self, limit: int = 25, offset: int = 0, action: str | None = None) -> dict:
        params: dict[str, object] = {"limit": limit, "offset": offset}
        if action:
            params["action"] = action
        return self._req("GET", "/audit", params=params)

    def audit_export_url(self) -> str:
        return f"{self.base_url}/audit/export"
