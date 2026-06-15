# Feature Planning Prompt

Use after **project manager** (`.agent/skills/project-manager.md`) creates `docs/project/BOARD.md`, and before implementation (`.agent/skills/development.md`).

## Prerequisites

- [ ] `docs/project/CHARTER.md` — scope and milestones (greenfield)
- [ ] `docs/project/BACKLOG.md` — user stories (features+)
- [ ] `docs/project/BOARD.md` — task IDs (T001, T010, …)

## Save To

`docs/plans/YYYY-MM-DD-<feature-name>.md`

## Plan Header (Required)

```markdown
# [Feature Name] Implementation Plan

**Goal:** [One sentence]
**Board:** docs/project/BOARD.md
**Stories:** US-001, US-002

**Architecture:** [2-3 sentences]
**Tech Stack:** [Key technologies]

---
```

## Task Granularity

Each technical step = one action (2–5 minutes). **Every `### Task` must reference a BOARD ID:**

```markdown
### Task 3: User model (BOARD: T010)
```

- Write failing test
- Run to verify fail
- Implement minimal pass
- Run to verify pass
- Commit

## Task Template

```markdown
### Task N: [Component Name]

**Files:**
- Create: `exact/path/to/file`
- Modify: `exact/path/to/existing:line-range`
- Test: `exact/path/to/test`

**Step 1:** Write failing test
**Step 2:** Run test → expect FAIL
**Step 3:** Minimal implementation
**Step 4:** Run test → expect PASS
**Step 5:** Commit
```

## Include In Every Plan

- [ ] Exact file paths for each task
- [ ] Test commands with expected output
- [ ] UI/UX acceptance criteria (if user-facing)
- [ ] API contracts and types
- [ ] Migration steps (if database changes)
- [ ] Rollback procedure
- [ ] Risks and mitigations

## Principles

- **DRY** — reuse existing utilities and patterns
- **YAGNI** — only what the spec requires
- **TDD** — tests before implementation where practical
- **Frequent commits** — one per passing task

## Hand Off

Execute with `.agent/skills/development.md` — mark BOARD.md checkboxes as tasks complete.
