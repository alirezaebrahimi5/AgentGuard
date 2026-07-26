"""Walk the sign-up flow against a running server.

Not a test — the suite covers this. This is the "does it actually work when you run it"
check, useful after changing anything in the login path.

    python scripts/verify-signup.py [base_url] [owner_api_key]
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path


def owner_key_from_env_file() -> str:
    """Read the owner key the running server was booted with."""
    env = Path(__file__).resolve().parent.parent / "backend" / ".env"
    if env.exists():
        match = re.search(r"^AGENTGUARD_OWNER_API_KEY=(.+)$", env.read_text(), re.M)
        if match:
            return match.group(1).strip()
    return "agk_local_owner_key"


BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
OWNER_KEY = (
    sys.argv[2]
    if len(sys.argv) > 2
    else os.environ.get("AGENTGUARD_OWNER_API_KEY") or owner_key_from_env_file()
)

failures: list[str] = []


def call(method: str, path: str, body: dict | None = None, **headers: str):
    req = urllib.request.Request(
        f"{BASE}{path}",
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json", **headers},
    )
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def check(label: str, ok: bool, detail: str = "") -> None:
    print(f"  {'PASS' if ok else 'FAIL'}  {label}{f' — {detail}' if detail else ''}")
    if not ok:
        failures.append(label)


def code_for(email: str) -> str:
    status, body = call("POST", "/auth/login/request", {"email": email})
    assert status == 200, body
    assert body.get("dev_code"), "dev mode must be on for this script"
    return body["dev_code"]


owner = {"X-API-Key": OWNER_KEY}
new_email = f"verify+{int(time.time())}@example.com"

print("\nconfig")
status, cfg = call("GET", "/auth/config")
check("auth config is public", status == 200, str(cfg))
check("dev mode on (needed by this script)", cfg.get("dev_mode") is True)
check("sign-up open", cfg.get("allow_signup") is True)

print("\nsign-up")
status, body = call("POST", "/auth/login/verify", {"email": new_email, "code": code_for(new_email)})
check("unknown address gets an account", status == 200, str(body)[:120])
user, token = body.get("user", {}), body.get("token", "")
check("flagged as newly created", body.get("created") is True)
check("starts on the free plan", user.get("plan") == "free")
check("not a superuser", user.get("is_superuser") is False)
check("admin of a personal workspace", bool(user.get("workspace_id")) and user.get("role") == "admin")

print("\nthe new account works")
bearer = {"Authorization": f"Bearer {token}"}
check("can list agents", call("GET", "/agents", **bearer)[0] == 200)
check("can list runs", call("GET", "/runs", **bearer)[0] == 200)
check("cannot reach the owner console", call("GET", "/platform/overview", **bearer)[0] == 403)

print("\nsecond sign-in")
status, again = call(
    "POST", "/auth/login/verify", {"email": new_email, "code": code_for(new_email)}
)
check("signs in without recreating", status == 200 and again.get("created") is False)
check("same account", again.get("user", {}).get("id") == user.get("id"))

print("\nowner console")
status, users = call("GET", "/platform/users?q=verify%2B", **owner)
listed = status == 200 and any(u["email"] == new_email for u in users)
check("self-served user is listed", listed, "" if listed else str(users)[:120])

print("\ninvite-only")
status, s = call("PATCH", "/platform/settings", {"allow_signup": False}, **owner)
check("owner can close sign-up", status == 200 and s.get("allow_signup") is False, str(s)[:120])
check("dev mode untouched by a partial patch", s.get("dev_mode") is True)

other = f"refused+{int(time.time())}@example.com"
status, body = call("POST", "/auth/login/verify", {"email": other, "code": code_for(other)})
check("new address refused while closed", status == 403, str(body)[:120])
status, body = call(
    "POST", "/auth/login/verify", {"email": new_email, "code": code_for(new_email)}
)
check("existing account still signs in", status == 200)

status, s = call("PATCH", "/platform/settings", {"allow_signup": True}, **owner)
check("sign-up reopened", s.get("allow_signup") is True)

print("\ndeactivation")
if listed:
    uid = next(u["id"] for u in users if u["email"] == new_email)
    call("PATCH", f"/platform/users/{uid}", {"is_active": False}, **owner)
    status, body = call(
        "POST", "/auth/login/verify", {"email": new_email, "code": code_for(new_email)}
    )
    check("deactivated account is not resurrected by signing in", status == 403, str(body)[:120])
else:
    check("deactivated account is not resurrected by signing in", False, "owner calls failed")

print(f"\n{'ALL PASSED' if not failures else f'{len(failures)} FAILED: ' + ', '.join(failures)}\n")
sys.exit(1 if failures else 0)
