# Email-OTP auth, platform admin, and mock-data removal

Status: in progress
Board tasks: T070–T079

## Problem

AgentGuard has no concept of logging in. The dashboard reads an API key out of
`localStorage`, defaulted to a hardcoded demo key, and every `(app)` route renders for
anyone who loads the page. There is also no platform owner: `/admin` is reachable by any
valid key, and `admin:ops` is defined in the RBAC table but never enforced. Plans can
only change through a Stripe webhook, so there is no way to provision a customer.

## Approach

Three changes that depend on each other, in order:

1. **Email OTP becomes the only way a human signs in.** A six-digit code, hashed at rest,
   ten-minute TTL, five attempts, per-email cooldown. Verifying mints an opaque session
   token (`ags_…`) stored as a SHA-256 hash so it is revocable and never readable from
   the database.
2. **Two credential types, one resolver.** `agk_…` API keys keep working for SDK and
   agent traffic — that is the product. Session tokens authenticate humans.
   `get_current_user` accepts either and the prefix routes the lookup.
3. **A platform owner above workspaces.** `User.is_superuser` gates a new `/platform`
   surface: toggle dev mode, create users, set their plan, rotate their key.

## Dev mode

A runtime flag in the database (not env), so the owner can flip it from the UI without a
redeploy. When on, `POST /auth/login/request` returns the OTP in its response body so the
product is testable without a mail server.

This is a deliberate authentication bypass, so it is fenced:

- Refused when `AGENTGUARD_ENVIRONMENT=production` unless
  `AGENTGUARD_ALLOW_DEV_MODE_IN_PRODUCTION=true` is also set.
- Logged at WARNING on every login that leaks a code, and on every toggle.
- Surfaced as a banner in the dashboard and on the login screen, so nobody runs a demo
  for a customer without noticing.
- Every toggle writes an audit-log entry naming the actor.

## Mock data

Deleted, not just disabled: `services/mock_data.py`, the `/admin/seed` endpoints, the
admin Mock Data tab, `make seed`, the dashboard client helpers, and the hardcoded landing
page fallback numbers. An empty dashboard is the honest state for a fresh install.

## Deliverables

| # | Task |
|---|------|
| T070 | Models: `User.is_superuser/full_name/last_login_at`, `PlatformSetting`, `LoginCode`, `AuthSession` + schema patches |
| T071 | Platform settings service with dev-mode guard rails |
| T072 | OTP request/verify/logout service + routes |
| T073 | Session-token auth in `get_current_user`; `require_superuser` |
| T074 | `/platform` routes: status, settings, user CRUD, plan assignment, key rotation |
| T075 | Owner bootstrap replaces demo-user seeding |
| T076 | Remove mock data end to end |
| T077 | Frontend `/login` (two-step OTP, dev-code autofill) + route guard + logout |
| T078 | Frontend `/platform` owner console (dev mode, users, plans) |
| T079 | Tests: OTP lifecycle, session auth, superuser gating, dev-mode guard rails |
| T080 | API keys stored as SHA-256 digests instead of plaintext (found while writing T078) |

## API key storage

Writing the owner console surfaced a problem in existing code. `hash_api_keys` defaulted
to true, but `store_api_key_for_user` wrote the **raw key** to `users.api_key` *and* a
bcrypt hash to `users.api_key_hash` — so hashing bought nothing against a database read.
The owner console makes this worse by design, since the owner now issues keys to
customers and a single dump would expose all of them.

Two things changed:

- `users.api_key` now holds a SHA-256 digest of the key. An API key carries 256 bits of
  entropy, so there is no dictionary to attack and a digest is sufficient — bcrypt buys
  nothing here and costs ~250 ms on every authenticated request.
- Lookup is two indexed equality checks (digest, then raw for legacy rows). The old code
  fell back to scanning every hashed user and running bcrypt on each, which let an
  attacker burn the CPU of an instance simply by presenting bad keys.

Rows written by older versions keep working through the bcrypt path and upgrade to a
digest the next time their key is rotated.

## Decisions

- **Opaque session tokens, not JWT.** Revocation matters more than statelessness here,
  and there is already a database on the request path.
- **Login codes use bcrypt; session tokens use SHA-256.** A six-digit code is low entropy,
  so a stolen database should not let anyone grind it offline. A session token carries 256
  bits of randomness, so there is nothing to grind, and a plain digest has the advantage of
  being indexable — which matters when it is checked on every request.
- **Creating a user does not email them.** The owner gets the API key back once and hands
  it over; the user then signs in with OTP like anyone else.
- **Sign-up is the login flow, not a second form.** An unclaimed address that verifies a
  code gets an account. Receiving the mail is already the identity check a registration
  form would be trying to perform, so a separate step would only add a way to fail. The
  account is created at the *verify* step, never at *request*, so typing someone else's
  address into the form provisions nothing. `allow_signup` turns it off for invite-only
  deployments, and a deactivated account is never resurrected this way — that stays the
  owner's decision to undo.
- **The owner cannot delete or demote themselves.** Locking yourself out of the only
  superuser account is unrecoverable without database access.

## Review follow-ups

Three findings came out of review of the finished branch. Two were fixed, one was kept.

- **`POST /auth/login/request` leaked account existence.** The body carried a `delivered`
  flag that was only true for real, active accounts, which is exactly the question the rest
  of the endpoint refuses to answer. The field is gone, and sending moved to a background
  task so response *timing* does not leak it either. `test_request_response_is_identical_for_known_and_unknown_emails`
  and `test_disabled_account_looks_like_an_unknown_one` pin this down.
- **Concurrent verification of one code minted several sessions.** Consumption was a
  read-modify-write, so parallel requests all saw an unconsumed code. It is now a
  conditional `UPDATE ... WHERE consumed_at IS NULL` and the row count decides the winner.
  Verified against the real server: six parallel verifies, one 200 and five 401s.
- **Kept: a correct code for a missing account returns 403, not 401.** This is
  distinguishable from a wrong code, but reaching it requires already holding a valid code,
  which outside dev mode means controlling the mailbox — so the caller learns nothing about
  an address that is not theirs. In exchange, a deactivated user is told to contact the
  owner instead of retyping a code that will never work. Dev mode does hand codes out
  freely, but it is a complete authentication bypass by design, so it changes nothing.

---

## Phase 2 — the platform console becomes its own product

`/platform` started as a page inside the customer dashboard, reachable by any superuser
session. It is now a separate dashboard with a separate login: **email + password at
`/platform/login`**, its own chrome, and its own credential.

### Why a password here and a code there

They are different populations. Customers are many, unknown, and hold nothing worth
protecting except their own workspace; an email code is the better credential for them —
nothing to remember, nothing to reuse, nothing in the database to steal. Operators are few,
known, and need to get in during an incident without waiting on a mailbox. That is the case
where a password earns its keep.

So passwords exist only for superusers. Trying to set one on a customer is a 400, not a
silent no-op: it would be a *downgrade* of their security, and the error says so.

### Three credentials, checked at the door

| Prefix | Surface | Issued by |
|--------|---------|-----------|
| `agk_` | Customer API, and the console for scripts | Provisioning, rotation |
| `ags_` | Customer dashboard only | Email code login |
| `agp_` | Platform console only | Password login |

`AuthSession.scope` records which surface a session belongs to, and the scope is part of
the *lookup query*, not a check bolted on after the row comes back. Getting it wrong is
therefore a failed lookup rather than a forgotten `if`. A customer session on `/platform`
is a 403 that says to use the admin password; a console token on `/runs` is a 401.

A superuser API key still opens the console, because automation should not have to drive a
browser. That is a deliberate exception and the only one.

### Handling a default password honestly

The request was for a default admin user and password. A password committed to a repository
is public knowledge, so it is treated as public rather than as a secret:

- `must_change_password` is set when the shipped default is used, and the console redirects
  every route to the password page until it is replaced;
- in production the bootstrap **refuses to set it at all** and logs an error, so the failure
  mode is "no password login" rather than "a password everyone knows";
- it is rejected as a *new* password, so it cannot be reinstated;
- an existing password is never overwritten from the environment — otherwise anyone who can
  edit the env file could take over a running console without knowing the current one.

Because of the third point, the walkthrough script cannot restore the default after it
rotates; it announces the replacement instead of pretending otherwise.

### Guessing is the threat model

Unlike a 256-bit token, a password can be attacked by guessing, so this is the one
credential with a lockout: five failures locks the account for fifteen minutes. Every
failure — unknown address, wrong password, not an admin, no password set — returns the same
401 with the same message, so probing reveals nothing. Changing a password revokes every
other console session, on the assumption that someone changing a password suspects one of
them. Losing the superuser bit kills live console sessions immediately rather than at
expiry.

### What the console shows

`platform_analytics` answers "how is the business doing" where the customer analytics
service answers "how is my workspace doing": totals across every workspace, a zero-filled
growth series, plan distribution with the MRR it implies, and the heaviest tenants. Plans
priced per contract report `null` rather than a fabricated figure — a made-up number in a
revenue column is worse than a visible gap.
