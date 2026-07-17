# AgentGuard — V1 Backlog

Epics for the production V1. ✅ = shipped this pass, 🔜 = scaffolded/partial, ⬜ = future sprint.

## E1 — Advanced Policy Engine
- ✅ Pre-built policy templates (Security / Privacy-GDPR / Cost / Compliance)
- ✅ Create policy from template
- ✅ Policy versioning & history
- ✅ Real-time evaluation with human-readable explanations (engine messages)
- 🔜 Visual rule builder (form + JSON mode in UI)
- ⬜ LLM-based detection evaluator (adapter point exists)

## E2 — Alerting & Monitoring
- ✅ Notification channels (Slack / Discord / Webhook / Email-stub)
- ✅ Fire on policy violation + severity
- ✅ Test-channel endpoint
- ⬜ Escalation policies, anomaly detection

## E3 — Team & Collaboration
- ✅ Workspace + membership + roles read model (Admin/Developer/Auditor/Viewer)
- ✅ Comments on runs
- 🔜 Shared agents & policies (workspace-scoped read)
- ⬜ Full multi-tenant auth rewrite + invitations

## E4 — Analytics & Insights
- ✅ Summary + time series (runs/violations/cost)
- ✅ Violations by type, agent risk heatmap data
- ✅ Frontend charts (Recharts)
- ⬜ Cost-savings modeling, agent comparison tool

## E5 — Compliance & Auditing
- ✅ Audit log (append-only) + list + CSV/JSON export
- 🔜 Retention policy config
- ⬜ Immutable/WORM storage mode, SOC2 evidence packs

## E6 — Integrations
- ✅ Framework-agnostic SDK (works with LangChain/CrewAI/etc. via decorator)
- 🔜 Webhook egress (Slack/Discord)
- ⬜ Native LangChain/LlamaIndex callbacks, Sentry/Datadog, CI/CD actions

## E7 — Enterprise
- ✅ API rate limiting + usage quotas
- 🔜 Billing/usage endpoints (Stripe test-mode scaffold)
- ⬜ SSO (Google/Microsoft/SAML/OIDC), org audit trails, air-gapped deploy

## E8 — Production Frontend (Next.js 15)
- ✅ Design system (dark-first), app shell (sidebar + topbar), theme toggle, toasts
- ✅ Dashboard, Agents, Runs explorer (+JSON viewer), Replay diff, Policies (+templates+test),
  Analytics, Settings, Onboarding
- ✅ Marketing landing page at `/` (animated, long-form)
- ✅ App dashboard at `/dashboard`
- ✅ Command palette / global search (⌘K)
- ✅ Pagination on all list views
- 🔜 Visual rule builder (form + JSON mode in UI)
- 🔜 Light-mode polish
- ⬜ Full a11y audit, mobile alert view
