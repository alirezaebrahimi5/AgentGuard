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
