# Code Review Prompt

Pre-merge review using `.agent/skills/reviewer.md`, `.agent/skills/senior-engineer.md`, and `.agent/skills/tester.md`.

## Review Checklist

### Correctness
- [ ] Logic handles edge cases and error paths
- [ ] Matches spec/plan requirements
- [ ] No regressions in existing behavior

### Security
- [ ] Input validated at boundaries
- [ ] No secrets in code or logs
- [ ] Auth/authz applied correctly
- [ ] SQL injection, XSS, CSRF considered

### Quality
- [ ] Follows project conventions
- [ ] Minimal, focused diff
- [ ] No unnecessary abstraction
- [ ] Clear naming and structure

### Testing
- [ ] Tests cover changed behavior
- [ ] Critical paths have tests
- [ ] No flaky or skipped tests without reason

### UI/UX (if applicable)
- [ ] Accessibility: keyboard, contrast, aria
- [ ] Responsive behavior
- [ ] Loading and error states
- [ ] Matches design spec

### Operations
- [ ] Observable: logs, errors have context
- [ ] Migrations reversible
- [ ] Performance acceptable

## Feedback Format

```markdown
### 🔴 Critical (must fix)
- [file:line] Issue → suggested fix

### 🟡 Suggestion (should fix)
- [file:line] Issue → suggested fix

### 🟢 Nice to have
- [file:line] Enhancement
```

## Verdict

End with: **Approve** / **Approve with suggestions** / **Request changes**
