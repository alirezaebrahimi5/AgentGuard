# AgentGuard — Board (MVP)

Single source of truth during the build. `[ ]` todo, `[x]` done.

## M1 — Backend ✅
- [x] T001 Project config (pydantic-settings), env handling
- [x] T002 Async DB engine/session (SQLite default, Postgres via URL), init_db
- [x] T003 Structured logging + request id middleware
- [x] T004 Models: User, Agent, Run, Policy, PolicyEvaluation
- [x] T005 Pydantic schemas for I/O
- [x] T006 API-key security dependency + demo seed
- [x] T007 Policy engine (PII, max_tool_calls, cost_guard, allow/deny)
- [x] T008 Routes: health/ready
- [x] T009 Routes: agents CRUD + api key issue
- [x] T010 Routes: runs record/list/get (+ policy eval on record)
- [x] T011 Routes: policies CRUD + test-against-run
- [x] T012 Routes: replay

## M2 — SDK ✅
- [x] T020 SDK config + client (httpx)
- [x] T021 Local policy module + presets
- [x] T022 `@secure_agent` decorator (record + enforce)
- [x] T023 `replay()` helper
- [x] T024 SDK packaging (pyproject) + README

## M3 — Dashboard ✅
- [x] T030 Streamlit app shell + API-key login + dark theme
- [x] T031 Home (cards + activity)
- [x] T032 Agents page
- [x] T033 Runs explorer + detail
- [x] T034 Replay viewer
- [x] T035 Policy manager

## M4 — Quality & Ops ✅
- [x] T040 pytest: policy engine
- [x] T041 pytest: API (agents/runs/policies/replay)
- [x] T042 pytest: SDK local policies
- [x] T043 requirements + Dockerfiles + docker-compose
- [x] T044 Root README quickstart + demo agent
- [x] T045 Install, run tests, boot end-to-end

## Verified
- 24 tests pass (13 backend + 11 SDK).
- API boots, seeds demo user, records runs, evaluates policies, replays.
- SDK decorator records + enforces locally; `examples/demo_agent.py` runs end-to-end.
- Streamlit dashboard boots (health 200).

## Docs
- [x] T050 Root README with product screenshots (`docs/screenshots/`)

## M5 — Real AI ✅ (plan: `docs/plans/2026-07-26-real-llm-integration.md`)
- [x] T060 `app/ai/` provider layer (Gemini, retry, usage, cache, pricing)
- [x] T061 LLM settings + key wiring
- [x] T062 `llm_judge` policy evaluator
- [x] T063 LLM policy templates
- [x] T064 Replay re-execution against a live model
- [x] T065 Real token/cost accounting from provider usage metadata
- [x] T066 `GET /ai/status` + `POST /ai/judge`
- [x] T067 Mock seeding off by default
- [x] T068 SDK defers `llm_judge`; real example agent; `record_usage()`
- [x] T069 Frontend: replay regenerate, AI status, `llm_judge` builder

### Verified (M5)
- 92 tests pass offline (79 backend + 13 SDK), 0 model calls.
- 5 live Gemini smoke tests pass, including judge resistance to injected instructions.
- End-to-end: real Gemini agent recorded, `llm_judge` blocked a PII leak with evidence at
  confidence 1.0 ($0.000077/judgement), replay regenerated a genuinely new output.

## M6 — Auth & platform owner ✅ (plan: `docs/plans/2026-07-26-otp-auth-and-platform-admin.md`)
- [x] T070 Models: `is_superuser`, `PlatformSetting`, `LoginCode`, `AuthSession` + schema patches
- [x] T071 Platform settings service; dev mode fenced off in production
- [x] T072 Email OTP request/verify/logout — bcrypt-hashed codes, TTL, attempt cap, cooldown
- [x] T073 Session tokens (`ags_`) alongside API keys (`agk_`) in one resolver
- [x] T074 `/platform`: overview, dev-mode toggle, user CRUD, plan assignment, key rotation
- [x] T075 Owner bootstrap replaces demo-user seeding
- [x] T076 Mock data deleted end to end (service, routes, UI tab, `make seed`, landing fallbacks)
- [x] T077 Frontend `/login` (two-step OTP, dev-code autofill), route guard, logout
- [x] T078 Frontend `/platform` owner console
- [x] T079 Tests: OTP lifecycle, sessions, superuser gating, dev-mode guard rails
- [x] T080 API keys stored as SHA-256 digests; key lookup no longer scans every user

### Verified (M6)
- 135 tests pass (122 backend + 13 SDK); 40 are new auth/platform tests.
- Live: owner signed in by email code, created a customer on the Pro plan, changed their
  plan, and the customer's own `/billing/usage` reflected it immediately.
- Dev mode off → `dev_code` is `null`; a non-owner gets 403 on `/platform`; disabling a
  user revokes their live sessions.
- Every API surface returns 401 anonymously; the frontend guard is UX only.
