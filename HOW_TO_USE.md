# How to Use This Template

## Just type what you want

Open this project in **Cursor** and type your idea. Nothing else.

```
I want a financial app in blockchain
```

The agent automatically:

1. Picks the best production approach (and pushes back if your idea is unsafe)
2. Brainstorms and writes a design doc
3. **Creates a project plan** — `docs/project/CHARTER.md`, `BACKLOG.md`, `BOARD.md`
4. Creates a technical implementation plan linked to the board
5. Designs the UI
6. Builds backend + frontend + Docker + tests — **tracking tasks on the board**
7. Reports milestone progress and self-reviews before done

**You do not need to:**
- Mention `AGENT.md`, skills, or file paths
- Run `/brainstorming` or other commands
- Choose workflow steps
- Ask for tests, Docker, or validation — they're included

### More examples (same simplicity)

```
Build me a SaaS dashboard for team analytics
```

```
Add Stripe payments to the checkout flow
```

```
Fix the API returning 500 on user signup
```

```
Make the landing page look more professional
```

### Optional: override the agent

Only if you want to steer:

```
I want a financial app in blockchain — use Solana not Ethereum
```

```
Prototype only, skip tests and Docker for now
```

```
Just brainstorm, don't code yet
```

---

## How autopilot works (for curious users)

A Cursor rule (`.cursor/rules/auto-workflow.mdc`) loads on every chat. The agent reads `AGENT.md` and `.agent/auto-orchestrator.md` silently and runs:

```
Assess → Recommend → Brainstorm → PM (scope/board) → Plan → Design → Implement → Test → Review
```

Details below are **optional reading** — you never need them to use the template.

---

## Reference: skill layers (automatic — you don't load these)

| Layer | Location |
|-------|----------|
| Autopilot brain | `.agent/auto-orchestrator.md` |
| Project Manager | `.agent/skills/project-manager.md` |
| Cursor auto-rule | `.cursor/rules/auto-workflow.mdc` |
| Project guides | `.agent/skills/` |
| aitmpl skills | `.claude/skills/` |

### Stack (agent picks automatically)

| Domain | Guide |
|--------|-------|
| Python / FastAPI | `.agent/skills/python-fastapi.md` |
| React / Next.js | `.agent/skills/react-nextjs.md` |
| LLM / AI | `.agent/skills/llm-developer.md` |
| DevOps | `.agent/skills/devops.md` |
| Real engineer mindset | `.agent/skills/real-engineer.md` |

### Area agents (used when coding in that folder)

- `frontend/AGENT.md` — React, Next.js
- `backend/AGENT.md` — Python, FastAPI, AI APIs
- `infrastructure/AGENT.md` — Docker, CI/CD

## Reference: install more aitmpl skills

```bash
npx claude-code-templates@latest --skill development/python-pro,development/fastapi-pro -y
```

Use `category/skill-name` format. Browse: https://www.aitmpl.com/skills/

## Reference: project structure

```
.cursor/rules/auto-workflow.mdc   # Makes autopilot work in Cursor
.agent/auto-orchestrator.md       # Full auto workflow logic
AGENT.md                          # Orchestrator entry point
docs/plans/                       # Auto-generated design + plans
.claude/skills/                   # aitmpl skills (agent uses internally)
frontend/  backend/  infrastructure/
```

## Troubleshooting

**Agent asks me to read AGENT.md or a skill**
- Ensure `.cursor/rules/auto-workflow.mdc` exists and Cursor rules are enabled for the project.

**Agent only talks, doesn't build**
- Say: `Build it now` or `Start implementing`
- Or: `Prototype only` / `Just brainstorm` to change mode

**Want manual control**
- Say: `Just brainstorm, don't code yet`
- Say: `Use Ethereum not Solana` to override defaults

## Links

- aitmpl skills: https://www.aitmpl.com/skills/
- aitmpl docs: https://docs.aitmpl.com/
