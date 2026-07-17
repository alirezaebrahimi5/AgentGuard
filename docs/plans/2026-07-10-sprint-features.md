# Plan: Sprint Features (Jul 10, 2026)

Linked tasks: SPRINT.md P0–P1 items.

## Scope (this session)

| # | Feature | Files | Done when |
|---|---------|-------|-----------|
| 1 | Visual policy rule builder | `components/policy-rule-builder.tsx`, policies page | Guided forms per type, live preview, inline edit |
| 2 | Stripe checkout (test mode) | `services/billing.py`, billing routes, settings Billing tab | Checkout session when key set; graceful mock otherwise |
| 3 | LangChain callback | `sdk/agentguard/integrations/langchain.py` | Handler records tools; documented in SDK README |
| 4 | Workspace invites (scaffold) | model, workspace routes, Team tab | POST invite + list pending |

## Out of scope
- LLM policy evaluator, SSO, WORM audit, full RBAC enforcement

## Verification
- `pytest backend/tests`
- `npm run build` frontend
- `pytest sdk/tests`
