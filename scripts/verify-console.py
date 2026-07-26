#!/usr/bin/env python3
"""Live check of the platform console: password login, separation, analytics.

Run against a local backend:

    .venv/bin/python scripts/verify-console.py

Exits non-zero on the first failure so it can be dropped into a smoke-test job.
"""

from __future__ import annotations

import os
import sys
import urllib.error
import urllib.request
from json import dumps, loads
from pathlib import Path

API = os.environ.get("AGENTGUARD_API_URL", "http://127.0.0.1:8000")
ROOT = Path(__file__).resolve().parents[1]

failures: list[str] = []


def env_value(key: str, default: str) -> str:
    if key in os.environ:
        return os.environ[key]
    env_file = ROOT / "backend" / ".env"
    if env_file.exists():
        for line in env_file.read_text().splitlines():
            if line.startswith(f"{key}="):
                return line.split("=", 1)[1].strip()
    return default


ADMIN_EMAIL = env_value("AGENTGUARD_ADMIN_EMAIL", "owner@agentguard.dev")
ADMIN_PASSWORD = env_value("AGENTGUARD_ADMIN_PASSWORD", "agentguard-admin")
OWNER_KEY = env_value("AGENTGUARD_OWNER_API_KEY", "agk_local_owner_key")


def call(method: str, path: str, body=None, headers=None) -> tuple[int, dict]:
    req = urllib.request.Request(
        f"{API}{path}",
        method=method,
        data=dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json", **(headers or {})},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as res:
            raw = res.read().decode()
            return res.status, loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        raw = e.read().decode()
        try:
            return e.code, loads(raw)
        except ValueError:
            return e.code, {"raw": raw}
    except urllib.error.URLError as e:
        print(f"Cannot reach {API}: {e.reason}")
        sys.exit(1)


def check(label: str, ok: bool, detail: str = "") -> None:
    print(f"{'PASS' if ok else 'FAIL'}  {label}{f' — {detail}' if detail and not ok else ''}")
    if not ok:
        failures.append(label)


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


print(f"Platform console check against {API}\n")

# --- sign in ------------------------------------------------------------------------
status, body = call(
    "POST", "/platform/auth/login", {"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}
)
check("admin signs in with a password", status == 200, f"{status} {body}")
if status != 200:
    sys.exit(1)

token = body["token"]
check("console token has its own prefix", token.startswith("agp_"), token[:8])
check("response identifies the admin", body["admin"]["email"] == ADMIN_EMAIL)

status, _ = call(
    "POST", "/platform/auth/login", {"email": ADMIN_EMAIL, "password": "definitely-wrong"}
)
check("wrong password is refused", status == 401, str(status))

status, unknown = call(
    "POST", "/platform/auth/login", {"email": "nobody@example.com", "password": "x"}
)
check("unknown admin is refused the same way", status == 401, str(status))

# --- console works ------------------------------------------------------------------
status, me = call("GET", "/platform/auth/me", headers=bearer(token))
check("console token opens /platform/auth/me", status == 200, str(status))

status, overview = call("GET", "/platform/overview", headers=bearer(token))
check("console token opens the overview", status == 200, str(status))

status, analytics = call("GET", "/platform/analytics?days=30", headers=bearer(token))
check("analytics returns a full report", status == 200, str(status))
if status == 200:
    check(
        "analytics covers the whole platform",
        {"overview", "growth", "plans", "top_workspaces", "violations_by_type"}
        <= set(analytics),
    )
    check("growth series is zero-filled", len(analytics["growth"]) == 31,
          str(len(analytics.get("growth", []))))
    enterprise = next(p for p in analytics["plans"] if p["plan"] == "enterprise")
    check("per-contract plans report no invented revenue", enterprise["mrr_usd"] is None)
    print(
        f"      users={analytics['overview']['total_users']} "
        f"runs={analytics['overview']['total_runs']} "
        f"workspaces={analytics['overview']['total_workspaces']}"
    )

status, users = call("GET", "/platform/users", headers=bearer(token))
check("console lists users", status == 200 and isinstance(users, list), str(status))

# --- separation ---------------------------------------------------------------------
status, _ = call("GET", "/auth/me", headers=bearer(token))
check("console token cannot read customer data", status == 401, str(status))

status, cfg = call("GET", "/auth/config")
if cfg.get("dev_mode"):
    _, req = call("POST", "/auth/login/request", {"email": ADMIN_EMAIL})
    code = req.get("dev_code")
    _, ver = call("POST", "/auth/login/verify", {"email": ADMIN_EMAIL, "code": code})
    app_token = ver.get("token", "")
    check("customer login still issues an ags_ token", app_token.startswith("ags_"))
    status, refused = call("GET", "/platform/overview", headers=bearer(app_token))
    check("a dashboard session cannot open the console", status == 403, str(status))
else:
    print("SKIP  dashboard-session separation (dev mode is off)")

status, _ = call("GET", "/platform/overview", headers={"X-API-Key": OWNER_KEY})
check("owner API key still works for scripts", status == 200, str(status))

status, _ = call("GET", "/platform/overview")
check("no credential is refused", status == 401, str(status))

# --- login page config --------------------------------------------------------------
status, conf = call("GET", "/platform/auth/config")
check("login config is public", status == 200, str(status))
check("password policy is published", conf.get("password_min_length", 0) >= 12)

# --- logout -------------------------------------------------------------------------
status, _ = call("POST", "/platform/auth/logout", headers=bearer(token))
check("logout succeeds", status == 200, str(status))
status, _ = call("GET", "/platform/overview", headers=bearer(token))
check("the token is dead afterwards", status == 401, str(status))

print()
if failures:
    print(f"{len(failures)} check(s) failed: {', '.join(failures)}")
    sys.exit(1)
print("All console checks passed.")
