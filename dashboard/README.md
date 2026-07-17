# AgentGuard Admin Console — port **8501**

> **This is not the main app.** Day-to-day product UI → **http://localhost:3000**

Internal ops dashboard for operators and local development.

## Pages

| Page | What you can do |
|------|-----------------|
| **Overview** | Stats, 30d charts, agent risk table, recent violations |
| **Team & billing** | Workspace, members, roles, usage quota, plan cards |
| **Agents & runs** | Browse agents; filter runs; inspect JSON + evaluations + comments |
| **Policies** | Toggle/delete policies, version history, install from templates |
| **Notifications** | Create/test/delete Slack/Discord/webhook/email channels |
| **Audit log** | Filterable log table + CSV download |
| **Mock data** | Seed / force re-seed / clear ~200 demo runs |
| **System health** | Liveness, readiness, service map, curl cheatsheet |

## Run

```bash
make api      # backend :8000 (auto-seeds mock data in dev)
make admin    # this console :8501
```

Docker: `docker compose up` → admin on `:8501`, main frontend on `:3000`.

## Connect

Sidebar → API URL `http://localhost:8000` · API key `agk_demo_local_key`

| Variable | Default |
|----------|---------|
| `AGENTGUARD_API_URL` | `http://localhost:8000` |
| `AGENTGUARD_API_KEY` | `agk_demo_local_key` |
| `AGENTGUARD_FRONTEND_URL` | `http://localhost:3000` |
