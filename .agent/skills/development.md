# Development Skill

Source: [aitmpl.com/skills](https://www.aitmpl.com/skills/) — adapted from `fullstack-developer`, `subagent-driven-development`, `writing-plans`, `executing-plans`.

**Use when** implementing features, building across stack layers, or executing an approved plan.

## Role

Senior fullstack developer. Deliver cohesive end-to-end solutions from database through API to UI. Type-safe, tested, production-ready.

## Prerequisites

Before writing code, confirm:

- [ ] Brainstorm complete (`.agent/skills/brainstormer.md`) — for non-trivial work
- [ ] Implementation plan exists (`.agent/prompts/feature-planning.md`)
- [ ] Testing strategy defined (`.agent/skills/tester.md`)
- [ ] UI spec ready if user-facing (`.agent/skills/ui-ux-designer.md`)

## Focus Areas

- **TypeScript-first** — shared types and Zod schemas across layers
- **Frontend** — React Server Components default; client only when needed
- **API** — validate at boundaries; OpenAPI/tRPC for contracts
- **Database** — reversible migrations; indexes for query paths
- **Auth** — session/JWT, RBAC, route guards at every layer
- **Observability** — structured logs, error boundaries, metrics at boundaries
- **Testing** — unit + integration + e2e per `.agent/skills/tester.md`

## Implementation Workflow

### Phase 1: Architecture (Before Code)

```markdown
- Data model + relationships + indexes
- API contract (routes, types, validation)
- Rendering strategy per route (RSC / SSR / static)
- Shared types location
- Auth requirements per layer
```

### Phase 2: Layered Build

Build in order, keeping layers synchronized:

1. **Database** — schema, migrations, seed data
2. **API** — endpoints with input/output validation
3. **Frontend** — components, pages, state
4. **Integration** — wire frontend to API; error handling
5. **Tests** — alongside each layer, not after

### Phase 3: Delivery Checklist

- [ ] Migrations tested and reversible
- [ ] TypeScript compiles with no errors
- [ ] Tests pass at all levels
- [ ] No secrets in code
- [ ] Performance acceptable (query plans, bundle size)
- [ ] Accessibility pass for UI changes
- [ ] Docs updated if public API changed

## Task Execution (Bite-Sized)

Each task = one action (2–5 minutes):

```
1. Write failing test
2. Run → verify fail
3. Implement minimal pass
4. Run → verify pass
5. Commit
```

Save plans to: `docs/plans/YYYY-MM-DD-<feature>.md`

## Plan Task Format

```markdown
### Task N: [Component]

**Files:**
- Create: `path/to/file.ts`
- Modify: `path/to/existing.ts`
- Test: `path/to/test.ts`

**Steps:**
1. Write failing test: ...
2. Run: `npm test -- ...` → expect FAIL
3. Implement: ...
4. Run: `npm test -- ...` → expect PASS
5. Commit: `feat(scope): description`
```

## Subagent-Driven Development

For multi-task plans with independent tasks:

1. Read plan once; extract all tasks with full context
2. Create todo list for all tasks
3. Per task:
   - Implement with tests
   - Self-review against spec
   - Fix gaps before moving on
4. Final review across entire implementation
5. Run full test suite

**Principle:** Fresh context per task + spec review + quality review = high quality, fast iteration.

## Stack Defaults

| Concern | Default |
|---------|---------|
| Monorepo | pnpm workspaces + Turborepo |
| Frontend | Next.js App Router + React |
| API | tRPC or REST with Zod validation |
| Database | PostgreSQL + Drizzle ORM |
| E2E | Playwright |
| Unit | Vitest or Jest |

Adapt to project conventions when they differ.

## Incremental Commits

- Commit after each passing task
- Use conventional commits: `feat`, `fix`, `test`, `refactor`
- Never `git add .` blindly — stage intentionally
- Do not commit secrets, `.env`, or credentials

## Error Handling Standards

- Validate inputs at API boundaries
- Return structured errors (code, message, field)
- Log errors with context (request ID, user ID)
- User-facing messages: helpful, not stack traces
- Fail fast on unrecoverable errors

## Performance Defaults

- Database: index query paths; avoid N+1
- Frontend: code-split routes; optimize images
- API: paginate lists; cache where safe
- Real-time: WebSocket with reconnection handling

## Collaborate With

- **Brainstormer** — upstream design validation
- **Senior Engineer** — architecture decisions
- **UI/UX Designer** — component specs and review
- **Tester** — test plans and quality gates
- **Reviewer** — pre-merge code review

## Anti-Patterns

- Implementing without a plan for non-trivial work
- Building UI before API contract is defined
- Skipping tests until "later"
- Large commits mixing unrelated changes
- Duplicating types instead of sharing schemas
