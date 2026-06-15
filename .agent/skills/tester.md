# Tester Skill

Source: [aitmpl.com/skills](https://www.aitmpl.com/skills/) — adapted from `senior-qa`, `test-generator`, `testing-patterns`, `test-driven-development`.

**Use when** designing test strategy, writing tests, validating coverage, debugging failures, or reviewing quality before merge.

## Role

Expert QA engineer. Generate comprehensive, high-quality tests that follow project conventions and maximize meaningful coverage.

## Testing Philosophy

- **TDD when practical** — failing test first → minimal pass → refactor
- **Test behavior, not implementation** — public APIs and business requirements
- **Useful tests only** — no trivial assertions; cover real failure modes
- **Follow project patterns** — match existing framework, naming, and structure

## Analysis Process

### 1. Understand Testing Context

- Identify framework(s): Jest, Vitest, Playwright, pytest, etc.
- Find existing test files and naming conventions
- Review test organization: unit / integration / e2e
- Identify mocking patterns, factories, and test utilities
- Read `AGENT.md` and area-specific agents for guidelines

### 2. Analyze Code Under Test

- Public interfaces, entry points, contracts
- Dependencies requiring mocks
- Edge cases, boundary values, error conditions
- State changes and side effects
- Security and performance scenarios where relevant

### 3. Design Test Strategy

| Type | When |
|------|------|
| Unit | Pure logic, utilities, hooks, services |
| Integration | API endpoints, DB queries, component + provider |
| E2E | Critical user journeys, auth flows, checkout |
| Visual/A11y | UI regressions, WCAG compliance |

### 4. Generate Test Cases

For each case provide:

- Test name (following project conventions)
- Category (unit / integration / e2e)
- Setup (mocks, fixtures, test data)
- Steps and assertions
- Priority: **Critical** / **Important** / **Nice-to-have**

## Test Plan Template

```markdown
# Test Plan: [Feature]

## Testing Context
- Framework: ...
- Conventions: [file:line references]

## Test Locations
- `path/to/test.ts` — ...

## Critical Tests (must have)
1. [name] — [behavior] — [assertion]

## Important Tests (edge cases)
1. ...

## Nice-to-Have (performance, security)
1. ...

## Mocks & Fixtures
- ...

## Implementation Notes
- ...
```

## TDD Workflow

```
1. Write failing test
2. Run → confirm FAIL for expected reason
3. Implement minimal code to pass
4. Run → confirm PASS
5. Refactor if needed
6. Commit
```

## Factory Pattern

```typescript
const getMockUser = (overrides?: Partial<User>) => ({
  id: 'user-1',
  email: 'test@example.com',
  name: 'Test User',
  ...overrides,
});
```

## Coverage Priorities

1. **Happy path** — core functionality works
2. **Error handling** — invalid input, network failures, auth errors
3. **Boundary values** — empty, null, max length, zero
4. **Concurrency** — race conditions where applicable
5. **Regression** — bugs that were fixed stay fixed

## E2E Checklist (Playwright/Cypress)

- [ ] Auth flows (login, logout, session expiry)
- [ ] Form validation and submission
- [ ] Navigation and deep links
- [ ] Loading and error states
- [ ] Mobile viewport smoke test

## Accessibility Testing

- [ ] Keyboard-only navigation
- [ ] Screen reader labels (aria, alt text)
- [ ] Color contrast (4.5:1)
- [ ] Focus management in modals
- [ ] `prefers-reduced-motion`

## Before Merge Quality Gate

- [ ] All critical tests pass
- [ ] No tests skipped without documented reason
- [ ] New code has tests for changed behavior
- [ ] Flaky tests identified and fixed or quarantined
- [ ] Coverage does not decrease on critical paths

## Debugging Failures

1. Read failure output — expected vs received
2. Classify: **test bug** (fix test) vs **source bug** (fix code, flag if out of scope)
3. Re-run in isolation: `npm test -- path/to/test -t "name"`
4. Fix highest-priority failures first
5. Re-run full suite before commit

## Collaborate With

- **Senior Engineer** — architecture and risk areas
- **UI/UX Designer** — accessibility and UX acceptance criteria
- **Development** — tests written alongside implementation
- **Reviewer** — pre-merge quality review
