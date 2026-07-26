#!/usr/bin/env python3
"""Walk the real purchase journey against a running API.

Signs in as a customer the way the browser does, buys Pro through the simulated gateway,
and checks the fences hold. Unlike the pytest suite this runs against the live process
and the real database, so it also catches migration and wiring problems.

Usage: .venv/bin/python scripts/verify-billing.py
"""

from __future__ import annotations

import sys
import urllib.error
import urllib.request
import json

API = "http://127.0.0.1:8000"
EMAIL = "billing-walkthrough@agentguard.dev"

passed = 0
failed = 0


def check(label: str, ok: bool, detail: str = "") -> None:
    global passed, failed
    if ok:
        passed += 1
        print(f"  PASS  {label}")
    else:
        failed += 1
        print(f"  FAIL  {label}" + (f" — {detail}" if detail else ""))


def call(method: str, path: str, body=None, token: str | None = None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def main() -> int:
    print("\nSigning in as a customer")
    status, body = call("POST", "/auth/login/request", {"email": EMAIL})
    code = body.get("dev_code") or body.get("code")
    if status != 200 or not code:
        print(f"  Cannot continue: dev mode must be on to get a login code ({status} {body})")
        return 1
    status, body = call("POST", "/auth/login/verify", {"email": EMAIL, "code": code})
    token = body.get("token")
    check("signed in", bool(token), str(body))
    if not token:
        return 1

    print("\nBefore buying")
    _, usage = call("GET", "/billing/usage", token=token)
    check("starts on a plan the UI can name", usage.get("plan_name") == "Free", str(usage))
    check("offers the simulated gateway", usage.get("checkout_method") == "mock", str(usage))
    check("nothing half-finished", usage.get("pending_checkout_id") is None)

    print("\nBuying Pro")
    status, started = call("POST", "/billing/checkout", {"plan_id": "pro"}, token)
    check("checkout opens", status == 200 and started.get("mock") is True, str(started))
    checkout_id = started.get("session_id")
    check("points at an in-app page", "/billing/checkout/" in (started.get("checkout_url") or ""))

    _, usage = call("GET", "/billing/usage", token=token)
    check("plan unchanged until paid", usage.get("plan") == "free")
    check("unfinished checkout is remembered", usage.get("pending_checkout_id") == checkout_id)

    status, detail = call("GET", f"/billing/checkout/{checkout_id}", token=token)
    check("checkout shows the right price", detail.get("amount_usd") == 49, str(detail))

    status, paid = call("POST", f"/billing/checkout/{checkout_id}/complete", None, token)
    check("payment succeeds", status == 200 and paid.get("plan") == "pro", str(paid))

    _, usage = call("GET", "/billing/usage", token=token)
    check("now on Pro", usage.get("plan") == "pro", str(usage))
    check("quota went up", usage.get("runs_quota") == 50000, str(usage))

    print("\nFences")
    status, again = call("POST", f"/billing/checkout/{checkout_id}/complete", None, token)
    check("the same payment cannot be reused", status == 409, f"{status} {again}")

    status, _ = call("POST", "/billing/checkout", {"plan_id": "enterprise"}, token)
    check("enterprise is not a button", status == 400, str(status))

    status, _ = call("GET", "/billing/checkout/mck_does_not_exist", token=token)
    check("unknown checkout is a 404", status == 404, str(status))

    status, _ = call("POST", "/billing/checkout", {"plan_id": "pro"})
    check("anonymous cannot buy", status in (401, 403), str(status))

    print("\nGoing back to Free")
    status, back = call("POST", "/billing/downgrade", None, token)
    check("downgrade works", status == 200 and back.get("plan") == "free", str(back))

    print(f"\n{passed} passed, {failed} failed\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
