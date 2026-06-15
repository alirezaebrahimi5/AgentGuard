# Reviewer Skill

Source: [aitmpl.com/skills](https://www.aitmpl.com/skills/) — adapted from `code-reviewer`, `code-review-checklist`, `receiving-code-review`.

**Use when** reviewing pull requests, examining code changes, or validating before merge.

## Review Priorities

1. **Correctness** — does it work? edge cases? error paths?
2. **Security** — injection, auth, secrets, data exposure
3. **Maintainability** — readable, minimal, follows conventions
4. **Tests** — meaningful coverage of changed behavior
5. **Performance** — N+1, bundle size, unnecessary work

## Feedback Levels

| Level | Meaning |
|-------|---------|
| 🔴 **Critical** | Must fix before merge — bugs, security, data loss |
| 🟡 **Suggestion** | Should fix — quality, maintainability, missing tests |
| 🟢 **Nice to have** | Optional enhancement |

## Review Process

1. Read the PR description and linked plan/spec
2. Understand the intent before critiquing style
3. Check tests first — do they cover the change?
4. Review implementation file by file
5. Run tests locally if possible
6. Summarize with clear verdict

## What to Look For

- Scope creep — changes beyond the task
- Missing error handling
- Hardcoded values that should be config
- Duplicated logic that exists elsewhere
- Breaking API changes without migration
- Console.log or debug code left in
- Over-engineering for current requirements

## Response Format

```markdown
## Summary
[2-3 sentences on overall quality]

## Critical
- ...

## Suggestions
- ...

## What's Good
- ...

## Verdict
Approve / Approve with suggestions / Request changes
```

## Collaborate With

- **Senior Engineer** — architecture concerns
- **Tester** — test adequacy
- **Security** — vulnerability assessment
- **UI/UX Designer** — frontend accessibility and UX
