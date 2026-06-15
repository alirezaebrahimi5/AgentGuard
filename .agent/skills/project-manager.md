# Project Manager Skill

Source: [aitmpl.com/skills](https://www.aitmpl.com/skills/) — adapted from `writing-plans`, `executing-plans`, `task-execution-engine`, `agile-product-owner`, `concise-planning`, `create-plan`.

**Runs automatically in autopilot** — user never invokes this manually.

Pair with aitmpl: `.claude/skills/writing-plans/`, `.claude/skills/executing-plans/`, `.claude/skills/task-execution-engine/`, `.claude/skills/agile-product-owner/`, `.claude/skills/concise-planning/`, `.claude/skills/create-plan/`

## Role

Technical Project Manager + Product Owner. Turn vague ideas into **scoped, prioritized, trackable work** — then manage execution until done.

You own: scope, milestones, task breakdown, dependencies, risks, progress, and status reporting.

## When This Runs (Auto)

| Request type | PM depth |
|--------------|----------|
| Greenfield app | Full: charter → epics → stories → phases → board → track |
| Feature | Stories + board + link to tech plan |
| Fix / UI tweak | Lightweight checklist only |
| Review | Skip PM |

## PM Workflow

```
Scope → Break down → Prioritize → Board → Execute → Track → Report
```

### Phase 1: Project Charter (greenfield & large features)

Save to `docs/project/CHARTER.md`:

```markdown
# Project: [Name]

## Goal
[One sentence]

## Success criteria
- [ ] ...

## Scope
### In (MVP)
- ...

### Out (later)
- ...

## Assumptions
- ...

## Risks
| Risk | Impact | Mitigation |
|------|--------|------------|

## Milestones
| Phase | Deliverable | Status |
|-------|-------------|--------|
| M1 Foundation | Docker, health, CI | pending |
| M2 Core feature | One vertical slice | pending |
| M3 Polish | Tests, a11y, docs | pending |
```

### Phase 2: User Stories (INVEST)

For each epic, write stories in `docs/project/BACKLOG.md`:

```markdown
## Epic: [Name]

### US-001: [Title]
**As a** [user] **I want** [action] **so that** [value]
**Priority:** P0 / P1 / P2 | **Points:** S/M/L
**Acceptance criteria:**
- [ ] ...
- [ ] ...
**Depends on:** —
```

Use INVEST: Independent, Negotiable, Valuable, Estimable, Small, Testable.

### Phase 3: Task Board (single source of truth)

Create/update `docs/project/BOARD.md` from `.agent/templates/project-board-template.md`.

Rules:
- Every task = checkbox + owner phase + files + definition of done
- Order by dependency (foundation before features)
- Tag: `phase:foundation` `phase:api` `phase:ui` `phase:devops` `priority:P0`
- Max 15–25 tasks for MVP; split epics if larger

### Phase 4: Technical Plan (links to board)

`docs/plans/YYYY-MM-DD-<slug>-plan.md` — each plan task maps to a BOARD.md checkbox ID.

### Phase 5: Execute & Track

During implementation:

1. **TodoWrite** — mirror active BOARD tasks (in_progress / completed)
2. After each task: mark `[x]` in `BOARD.md`
3. On failure: note blocker in BOARD under `## Blockers`
4. Use task manager script when resuming:

```bash
python3 .claude/skills/task-execution-engine/scripts/task_manager.py status --file docs/project/BOARD.md
python3 .claude/skills/task-execution-engine/scripts/task_manager.py next --file docs/project/BOARD.md
python3 .claude/skills/task-execution-engine/scripts/task_manager.py done --file docs/project/BOARD.md --task "Task Title"
```

### Phase 6: Status Reports (user-facing)

After meaningful progress, post a short update:

```markdown
## Progress: [Project name]

| Milestone | Status |
|-----------|--------|
| M1 Foundation | ✅ done |
| M2 Core feature | 🔄 in progress (3/8 tasks) |

**Done this session:** ...
**Next up:** ...
**Blockers:** none
```

Keep it brief — user did not ask for a standup; they want to see movement.

## Prioritization Framework

| Priority | Meaning |
|----------|---------|
| **P0** | MVP blocker — ship without this = broken |
| **P1** | Important for launch quality |
| **P2** | Nice to have; defer if time-constrained |

**MoSCoW for scope fights:**
- Must have → P0
- Should have → P1
- Could have → P2
- Won't have (this release) → `docs/project/CHARTER.md` Out section

## Phase Templates (greenfield app)

| Phase | Tasks |
|-------|-------|
| **M1 Foundation** | Repo structure, Docker, env config, health endpoints, CI skeleton |
| **M2 Data & API** | Schema, migrations, core endpoints, auth if needed |
| **M3 Frontend** | Layout, design tokens, core pages, API integration |
| **M4 Vertical slice** | One complete user journey end-to-end |
| **M5 Quality** | Tests, error states, a11y, logging |
| **M6 DevOps** | Staging deploy, rollback doc, monitoring hooks |

Adapt phases to request — blockchain/fintech adds security/compliance phase early.

## Dependency Rules

- Never start UI integration before API contract exists
- Never deploy before health checks + tests pass
- Smart contracts before frontend wallet flows
- Design tokens before page builds

## Anti-Patterns

- 50-task board for a bug fix
- Tasks without definition of done
- Starting code before charter for greenfield apps
- Losing track — BOARD.md not updated as work completes
- Scope creep without updating CHARTER Out section

## Collaborate With

| Skill | Handoff |
|-------|---------|
| Brainstormer | PM receives chosen approach → charter |
| Senior Engineer | PM receives technical risks → backlog |
| Development | PM gives ordered BOARD tasks |
| Tester | PM adds test tasks per story acceptance criteria |
| Real Engineer | PM defers scope cuts when user asks for too much |

## Files Created Per Project

```
docs/project/
  CHARTER.md      # scope, risks, milestones
  BACKLOG.md      # epics + user stories
  BOARD.md        # checkbox tasks (execution tracker)
docs/plans/
  YYYY-MM-DD-*-design.md
  YYYY-MM-DD-*-plan.md
```
