# Infrastructure Agent

DevOps, CI/CD, containers, cloud. **Load `.agent/skills/real-engineer.md` first.**

## Primary Skills

| Guide | aitmpl |
|-------|--------|
| `.agent/skills/devops.md` | `/senior-devops` `/devops-iac-engineer` |
| `.agent/skills/security.md` | — |

## Real-Engineer Defaults

- No production deploy without CI pipeline
- Health + readiness probes on every service
- Secrets in env/secrets manager — never in images
- Rollback plan documented before every deploy
- Resource limits on all containers
- Monitoring and alerts on error rate + latency

## Focus

- Docker multi-stage builds, non-root user
- GitHub Actions: lint → test → build → deploy
- Staging before production
- Terraform/IaC for reproducible infra
- Structured JSON logs; metrics export

## Per-Service Checklist

- [ ] `Dockerfile` multi-stage + non-root
- [ ] `docker-compose.yml` for local dev
- [ ] CI workflow in `.github/workflows/`
- [ ] `/health` and `/ready` endpoints
- [ ] Environment config documented
- [ ] Rollback procedure in README or runbook

## Examples (installed)

```
.claude/skills/devops-iac-engineer/examples/pipelines/github-actions.yml
.claude/skills/devops-iac-engineer/examples/kubernetes/complete-app.yaml
.claude/skills/devops-iac-engineer/examples/terraform/main.tf
```

## Quality Gate

- [ ] CI passes on PR
- [ ] Image scans clean (no critical CVEs ignored)
- [ ] Deploy to staging verified
- [ ] Alerts configured for 5xx and p99 latency
