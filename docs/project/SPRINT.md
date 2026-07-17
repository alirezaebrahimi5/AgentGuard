# AgentGuard — Sprint Priorities (Jul 2026)

What to build next, ordered by impact vs effort. ✅ = done this sprint.

## Just shipped
- ✅ Paginated list APIs (agents, policies, runs, audit, channels, comments)
- ✅ Marketing landing page at `/` with animations
- ✅ App dashboard moved to `/dashboard`
- ✅ Command palette (⌘K) global search
- ✅ Audit retention settings (Settings → Compliance)
- ✅ Visual policy rule builder + inline edit
- ✅ Stripe checkout endpoint (mock when keys unset)
- ✅ Workspace invite scaffold (POST + list)
- ✅ LangChain callback handler (`agentguard.integrations.langchain`)

## Next up — high impact
| Priority | Item | Epic | Effort | Why |
|----------|------|------|--------|-----|
| P0 | Invite accept flow + email delivery | E3 | M | Complete team onboarding |
| P1 | Stripe webhook → upgrade workspace plan | E7 | M | Close billing loop |
| P1 | LangChain docs + example script | E6 | S | Adoption |
| P2 | LLM-based policy evaluator | E1 | L | Differentiator |
| P2 | Escalation policies for alerts | E2 | M | Enterprise alerting |
| P2 | Mobile-responsive app shell | E8 | S | Field/on-call usage |

## Partial — finish these
- 🔜 Visual rule builder → add guided forms per policy type on Policies page
- 🔜 Billing scaffold → connect Stripe test keys + checkout session
- 🔜 Shared agents → scope list APIs to workspace_id not just user_id
- 🔜 Webhook egress → document + test outbound webhooks for violations

## Future (post-V1)
- SSO (Google/OIDC/SAML)
- WORM / immutable audit storage
- CI/CD GitHub Action for policy tests
- Sentry / Datadog exporters
