# Auto Orchestrator

**You found this because the user typed something simple like "I want a financial app in blockchain".**

They should not reference skills, files, or workflow. You run everything below automatically.

## Trigger Examples

These are all valid user messages — handle them the same way:

```
I want a financial app in blockchain
Build me a SaaS dashboard for invoicing
Add user login
Fix the payment bug
Make the homepage look better
```

## Step 0: Classify Request

| Type | Signals | Workflow depth |
|------|---------|----------------|
| **Greenfield app** | "I want", "build me", "create app", new product | Full: assess → brainstorm → **PM charter** → **PM board** → plan → design → scaffold → implement → test |
| **Feature** | "add", "implement", new capability | **PM stories + board** → plan → implement → test |
| **Fix** | "fix", "bug", "broken", "error" | Reproduce → test → fix → verify |
| **UI** | "design", "look", "layout", "homepage" | Design → implement → a11y check |
| **Review** | "review", "check", "audit" | Review checklist only |

## Step 1: Assess (Real Engineer)

Silently load `.agent/skills/real-engineer.md`.

- Restate the **real** problem in one sentence
- If the ask is risky or naive (e.g. custodial wallets, keys in frontend), **recommend better** and proceed with the safer design
- Pick stack from constraints — adapt if repo already has code

**Do not ask** "which stack?" unless the repo is empty AND approaches are equally valid.

## Step 2: Brainstorm (auto, not interactive)

Silently load `.agent/skills/brainstormer.md`.

Generate internally:
- Conservative / Balanced / Ambitious
- **Choose Balanced** (or Ambitious for greenfield apps) and document in `docs/plans/YYYY-MM-DD-<slug>-design.md`

For greenfield apps, include in design doc:
- Core user flows
- Data model sketch
- API surface
- Security model (especially fintech/blockchain: keys, signing, compliance note)
- MVP scope vs later

**One optional question** only if product direction is genuinely ambiguous (e.g. DeFi vs NFT marketplace). Otherwise decide.

## Step 2b: Project Management (auto)

Silently load `.agent/skills/project-manager.md`.

**Greenfield / large features:**
1. Create `docs/project/CHARTER.md` — goal, MVP scope, out-of-scope, risks, milestones
2. Create `docs/project/BACKLOG.md` — epics + INVEST user stories with acceptance criteria
3. Create `docs/project/BOARD.md` from `.agent/templates/project-board-template.md` — phased checkbox tasks (T001…)

**Small features:** lightweight `docs/project/BOARD.md` only (5–10 tasks).

**During implementation:**
- Sync **TodoWrite** with BOARD.md active tasks
- Mark `[x]` on BOARD as each task completes
- Post brief progress updates at milestone boundaries
- Use `task_manager.py` when resuming interrupted work

## Step 3: Technical Plan

Silently load `.agent/prompts/feature-planning.md`.

Write `docs/plans/YYYY-MM-DD-<slug>-plan.md` with bite-sized tasks. **Each plan task must map to a BOARD.md task ID (T001, T010, …).**

## Step 4: Design UI (if user-facing)

Silently load `.agent/skills/ui-ux-designer.md`.

For apps with UI:
```bash
python3 .claude/skills/ui-ux-pro-max/scripts/search.py "<product> <industry>" --design-system -p "<AppName>"
```
Apply tokens to scaffold. Fintech/blockchain: trust, clarity, no crypto-bro aesthetic; strong contrast; clear transaction states.

## Step 5: Implement

Silently load stack skills:
- `.agent/skills/python-fastapi.md` + `backend/AGENT.md` — API, services, DB
- `.agent/skills/react-nextjs.md` + `frontend/AGENT.md` — UI
- `.agent/skills/llm-developer.md` — if AI features
- `.agent/skills/devops.md` + `infrastructure/AGENT.md` — Docker, CI
- `.agent/skills/development.md` — execution discipline

Greenfield scaffold order:
1. `docker-compose.yml` — db, api, web
2. Backend: FastAPI app structure, health endpoints, config
3. Frontend: Next.js app, layout, design tokens
4. Shared types / OpenAPI
5. Core feature slice (one vertical path working end-to-end)
6. Tests per layer

## Step 6: Test

Silently load `.agent/skills/tester.md`.

- pytest for API
- Vitest/Playwright for frontend when present
- Run tests; fix failures before claiming done

## Step 7: Self-Review

Silently load `.agent/prompts/code-review.md`.

Verify production checklist from `.agent/memory/constraints.md`.

## Domain: Blockchain / Fintech

When user mentions blockchain, finance, crypto, DeFi:

**Auto-apply:**
- Non-custodial or HSM/kms signing — never raw private keys in browser storage
- Transaction state machine: pending → confirmed → failed
- Rate limits on RPC endpoints; fallback providers
- Audit trail for money-moving actions
- Clear legal/disclaimer placeholders in UI
- Use established libs: viem/wagmi (EVM), anchor (Solana) — match chain user implied

**Push back on:**
- "Store wallet seed in localStorage"
- Smart contracts without testnet deploy path
- No error handling on failed txs

## What the User Sees

Keep updates short:

```markdown
## Building: [name]
**Approach:** [one line]
**Stack:** FastAPI + Next.js + ...
**Progress:** M1 ✅ | M2 🔄 3/8 tasks

[Progress as you work — update BOARD.md checkboxes as you go]
```

## What the User Never Has to Do

- Mention AGENT.md, skills, or `.agent/` paths
- Run `/brainstorming` or other slash commands (you use project guides + `.claude/skills/` content internally)
- Choose Conservative/Balanced/Ambitious unless they want to
- Write plans manually
- Ask for tests or Docker — you add them
