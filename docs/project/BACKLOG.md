# AgentGuard — V1 Backlog

Epics for the production V1. ✅ = shipped this pass, 🔜 = scaffolded/partial, ⬜ = future sprint.

## E1 — Advanced Policy Engine
- ✅ Pre-built policy templates (Security / Privacy-GDPR / Cost / Compliance)
- ✅ Create policy from template
- ✅ Policy versioning & history
- ✅ Real-time evaluation with human-readable explanations (engine messages)
- 🔜 Visual rule builder (form + JSON mode in UI)
- ✅ LLM-based detection evaluator (`llm_judge`: Gemini, structured verdicts, confidence
  threshold, verdict cache, fail-open/closed) + AI templates for injection / brand safety /
  unsupported claims
- ⬜ Multi-provider routing (OpenAI, Anthropic) behind the `LLMProvider` protocol
- ⬜ Shared verdict cache (Redis) so the throttle holds across workers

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

## E4a — Real AI (shipped)
- ✅ Gemini provider (`google-genai`): JSON mode, retry with provider Retry-After, timeouts
- ✅ Request-scoped token/cost accounting from provider usage metadata
- ✅ Replay re-execution on a live model (`regenerate=true`) with real tokens and cost
- ✅ Price table split input/output, longest-prefix model matching
- ✅ `GET /ai/status`, `POST /ai/judge` rule preview
- ⬜ Batch backtest: re-judge historical runs against a new rule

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
