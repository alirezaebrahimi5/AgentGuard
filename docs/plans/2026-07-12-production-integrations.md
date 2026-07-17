# Production features + third-party mock/live mode

**Date:** 2026-07-12  
**Board:** E1–E7 production hardening

## Env switch

```bash
# mock = no external calls; log/simulate responses (default for local dev)
AGENTGUARD_INTEGRATIONS_MODE=mock

# live = use real credentials from .env (Stripe, SMTP, etc.)
AGENTGUARD_INTEGRATIONS_MODE=live
```

| Integration | Mock behavior | Live credentials |
|-------------|---------------|------------------|
| Stripe checkout | Returns mock checkout payload | `AGENTGUARD_STRIPE_SECRET_KEY`, `STRIPE_PRICE_PRO` |
| Stripe webhooks | Skipped / test endpoint | `AGENTGUARD_STRIPE_WEBHOOK_SECRET` |
| Email (invites, alerts) | Log to stdout | `SMTP_*` or `RESEND_API_KEY` |
| Slack/Discord/webhooks | Still POST if URL set (optional) | Channel target URL |

## Features shipped this pass

- [x] `integrations_mode` + provider registry
- [x] Email provider (mock / SMTP / Resend)
- [x] Stripe billing provider (mock / live) + webhook → plan upgrade
- [x] RBAC enforcement on mutating routes
- [x] API key hashing + rotation endpoint
- [x] Workspace `policy_mode`: enforce | monitor
- [x] Run recording quota vs plan
- [x] Idempotency-Key on POST /runs/record
- [x] Invite accept flow + invite email
- [x] Audit retention purge endpoint
- [x] Prometheus-style /metrics
- [x] SDK local spool + retry

## Follow-up (not in this pass)

- Alembic migrations (schema auto-create still used)
- Full SSO / OAuth
- Celery-backed alert retries
- PagerDuty adapter
