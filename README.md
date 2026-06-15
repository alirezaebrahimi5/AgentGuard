# AI Senior Engineer Repository Template

**Just type what you want.** The agent runs the full workflow automatically.

```
I want a financial app in blockchain
```

No skills to mention. No files to `@`. No steps to choose.

→ See [HOW_TO_USE.md](HOW_TO_USE.md) for examples.

## What happens automatically

1. Best production approach (pushes back if unsafe)
2. Design doc + **project charter, backlog, task board**
3. Technical plan linked to `docs/project/BOARD.md`
4. UI design (fintech-appropriate)
5. FastAPI + Next.js + Docker + tests — tasks checked off as it goes
6. Milestone progress report + self-review

Stack: **Python · FastAPI · React · Next.js · LLM · DevOps · Web3**

## Setup

1. Open this folder in **Cursor**
2. Start a new Agent chat
3. Type your idea

Autopilot is enabled via `.cursor/rules/auto-workflow.mdc`.

## Override (optional)

```
I want a financial app in blockchain — use Solana
Prototype only, skip Docker
Just brainstorm, don't code
```

## Docs

| File | Purpose |
|------|---------|
| [HOW_TO_USE.md](HOW_TO_USE.md) | Simple usage + examples |
| [AGENT.md](AGENT.md) | Orchestrator (agent reads this; you don't need to) |
| `.agent/auto-orchestrator.md` | Auto workflow logic |

Skills from [aitmpl.com/skills](https://www.aitmpl.com/skills/) — installed in `.claude/skills/`, used internally by the agent.
