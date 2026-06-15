# Project Board: [Project Name]

> Auto-managed by project-manager skill. Updated as tasks complete.

**Status:** `planning` | `in_progress` | `blocked` | `done`
**Current milestone:** M1 Foundation
**Last updated:** YYYY-MM-DD

## Blockers

_None_

---

## M1: Foundation `phase:foundation`

- [ ] **T001: Project scaffold** `priority:P0` `phase:foundation`
  - files: docker-compose.yml, backend/, frontend/
  - DoD: docker compose up starts db + api + web without errors

- [ ] **T002: Health endpoints** `priority:P0` `phase:foundation` `deps:T001`
  - files: backend health routes
  - DoD: GET /health returns 200; GET /ready checks DB

- [ ] **T003: CI pipeline** `priority:P1` `phase:devops` `deps:T001`
  - files: .github/workflows/ci.yml
  - DoD: lint + test run on push

---

## M2: Core API `phase:api`

- [ ] **T010: Data models + migration** `priority:P0` `phase:api` `deps:T002`
  - files: models/, alembic/
  - DoD: migration up/down works; seed data optional

- [ ] **T011: Core endpoints** `priority:P0` `phase:api` `deps:T010`
  - files: api/routes/
  - DoD: CRUD for main entity; Pydantic validation; integration tests pass

---

## M3: Frontend `phase:ui`

- [ ] **T020: App shell + design tokens** `priority:P0` `phase:ui` `deps:T001`
  - files: frontend/app/, globals.css
  - DoD: layout, typography, colors applied; mobile responsive

- [ ] **T021: Core pages wired to API** `priority:P0` `phase:ui` `deps:T011,T020`
  - files: frontend/app/ pages
  - DoD: loading/error/empty states; main user flow works in browser

---

## M4: Quality `phase:quality`

- [ ] **T030: Test suite green** `priority:P0` `phase:quality` `deps:T011,T021`
  - DoD: pytest + frontend tests pass; critical paths covered

- [ ] **T031: Production checklist** `priority:P1` `phase:quality` `deps:T030`
  - DoD: constraints.md checklist verified; self-review done

---

## Completed

_Move finished tasks here with date._
