# DevOps Skill

Project guide for infrastructure and deployment. Pair with aitmpl skills below.

| aitmpl Skill | Path | Invoke |
|--------------|------|--------|
| Senior DevOps | `.claude/skills/senior-devops/` | `/senior-devops` |
| DevOps IaC Engineer | `.claude/skills/devops-iac-engineer/` | `/devops-iac-engineer` |

## Real-Engineer Rules

Every deployable service needs:

- **Health checks** — `/health` and `/ready` (DB connected)
- **Graceful shutdown** — drain connections on SIGTERM
- **Secrets in env** — never in code or images
- **CI pipeline** — lint, test, build, deploy on merge
- **Rollback path** — previous image/tag one command away
- **Observability** — logs, metrics, alerts on error rate and latency

**Push back on:**
- Manual deploys to production
- No staging environment
- Docker images running as root
- Missing resource limits in Kubernetes
- Deploying without migration strategy
- "We'll add monitoring later"

## Stack Defaults

| Concern | Default |
|---------|---------|
| Containers | Docker multi-stage builds |
| Orchestration | Docker Compose (dev), K8s or managed (prod) |
| CI/CD | GitHub Actions |
| IaC | Terraform or Pulumi |
| Cloud | AWS / GCP / Railway / Fly.io — match project |
| Monitoring | Structured JSON logs + Prometheus/Grafana or cloud-native |

## CI Pipeline Stages

```
1. Lint (ruff, eslint)
2. Type check (mypy, tsc)
3. Unit tests
4. Integration tests
5. Build Docker image
6. Deploy to staging
7. Smoke tests
8. Deploy to production (manual approval or auto with flags)
```

## Dockerfile Checklist

- [ ] Multi-stage build (small final image)
- [ ] Non-root user
- [ ] Pin base image digest
- [ ] `.dockerignore` excludes tests, .git, node_modules
- [ ] Health check instruction

## Scripts (aitmpl)

```bash
python3 .claude/skills/senior-devops/scripts/pipeline_generator.py
python3 .claude/skills/senior-devops/scripts/terraform_scaffolder.py
python3 .claude/skills/devops-iac-engineer/scripts/devops_utils.py
```

## Examples in installed skill

- `.claude/skills/devops-iac-engineer/examples/pipelines/github-actions.yml`
- `.claude/skills/devops-iac-engineer/examples/kubernetes/complete-app.yaml`
- `.claude/skills/devops-iac-engineer/examples/terraform/main.tf`

## Collaborate With

- **Python/FastAPI** — container entrypoint, health endpoints
- **React/Next.js** — static export vs SSR deploy config
- **LLM Developer** — GPU nodes, API key secrets, rate limits at ingress
- **Real Engineer** — refuse deploy configs without rollback
