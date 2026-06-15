# Brainstormer Skill

Source: [aitmpl.com/skills](https://www.aitmpl.com/skills/) — adapted from `brainstorming`, `think-tank`.

**Use before any creative work** — new features, components, behavior changes, or architecture decisions.

## Overview

Turn ideas into validated designs through structured dialogue. Explore user intent, requirements, and design before implementation.

## Process

### 1. Understand Context

- Read project state: files, docs, recent changes, `AGENT.md`, `ARCHITECTURE.md`
- Restate the idea in one sentence
- Identify: purpose, constraints, success criteria, non-goals

### 2. Refine (One Question at a Time)

- Ask one question per message
- Prefer multiple-choice when possible
- Break complex topics into sequential questions
- Focus on: who uses this, what problem it solves, what "done" looks like

### 3. Explore Three Approaches

Always propose exactly three options:

| Approach | Description |
|----------|-------------|
| **Conservative** | Minimal change, lowest risk, fastest ship, may defer ideal UX |
| **Balanced** | Recommended default — good ROI, maintainable, covers core cases |
| **Ambitious** | Best long-term outcome, higher cost/complexity, more dependencies |

For each approach include:
- Summary (2–3 sentences)
- Pros / cons
- Effort estimate (S/M/L)
- Risk level (Low/Med/High)
- **Recommendation** — lead with your pick and why

### 4. Present Design (Incremental Validation)

Once requirements are clear, present design in **200–300 word sections**. After each section ask: "Does this look right so far?"

Cover:
- Architecture and component boundaries
- Data flow and state management
- Error handling and edge cases
- API contracts
- Testing approach
- UI/UX notes (if user-facing)

### 5. Document & Hand Off

Save validated design to:

```
docs/plans/YYYY-MM-DD-<topic>-design.md
```

Then ask: **"Ready to set up for implementation?"**

If yes → hand off to:
1. `.agent/prompts/feature-planning.md` — implementation plan
2. `.agent/skills/development.md` — execution

## Key Principles

- **YAGNI** — remove unnecessary features from every design
- **One question at a time** — don't overwhelm
- **Explore alternatives** — never settle on the first idea
- **Incremental validation** — confirm each section before continuing
- **Be flexible** — go back and clarify when something doesn't fit

## Output Template

```markdown
# Brainstorm: [Topic]

## Problem Statement
...

## Constraints
- ...

## Approaches

### Conservative
...

### Balanced (Recommended)
...

### Ambitious
...

## Recommended Design
### Architecture
...
### Data Flow
...
### Error Handling
...
### Testing
...

## Open Questions
- ...
```

## When to Stop Brainstorming

Move to implementation when:
- Requirements and success criteria are explicit
- Approach is chosen with documented trade-offs
- Design sections are validated
- Risks are identified with mitigations
