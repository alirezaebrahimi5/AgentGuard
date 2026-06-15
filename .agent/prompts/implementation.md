# Implementation Prompt

Execute an approved plan using `.agent/skills/development.md`.

## Announce

"I'm implementing using the development skill."

## Prerequisites

- [ ] Plan exists and maps to `docs/project/BOARD.md`
- [ ] Brainstorm/design validated (if non-trivial)
- [ ] UI spec ready (if user-facing) — `.agent/skills/ui-ux-designer.md`

## Execution Rules

1. Read BOARD.md; pick next unchecked task (or use `task_manager.py next`)
2. Create a todo list from BOARD active milestone
3. Execute tasks in order — one at a time
4. Per task: test → implement → verify → **mark `[x]` on BOARD.md** → commit
5. Do not skip ahead or batch unrelated changes
6. Match existing code conventions exactly

## Per-Task Loop

```
Write failing test
  → Run (expect FAIL)
  → Implement minimal code
  → Run (expect PASS)
  → Self-review against spec
  → Commit
  → Mark task complete
```

## Quality Gates (Before Marking Done)

- [ ] All plan tasks complete
- [ ] Tests pass: unit, integration, e2e as applicable
- [ ] TypeScript/linter clean
- [ ] No secrets committed
- [ ] UI accessibility pass (if frontend)
- [ ] Docs updated for API changes

## When Blocked

- Re-read plan and brainstorm doc
- Check area agents: `frontend/AGENT.md`, `backend/AGENT.md`
- Ask one specific question — don't guess

## Hand Off

When implementation complete → `.agent/skills/tester.md` for final validation, then `.agent/prompts/code-review.md`
