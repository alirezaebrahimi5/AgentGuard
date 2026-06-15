# Python & FastAPI Skill

Project guide for backend Python work. Pair with aitmpl: `.claude/skills/python-pro/`, `.claude/skills/fastapi-pro/`, `.claude/skills/fastapi-endpoint/`.

**Invoke:** `/python-pro` `/fastapi-pro` `/fastapi-endpoint`

## Stack Defaults

- Python 3.12+
- FastAPI with async endpoints
- Pydantic v2 for request/response models
- SQLAlchemy 2.0 async + Alembic migrations
- uv for package management, ruff for lint/format
- pytest + httpx for API tests

## Real-Engineer Rules

- **Always** use dependency injection for DB sessions and auth
- **Always** validate input with Pydantic — never trust raw dicts
- **Always** return structured errors: `{ "detail": "...", "code": "..." }`
- **Never** block the event loop with sync I/O in async routes
- **Never** expose internal errors to clients

## API Design

```python
# Router structure
app/
  api/
    v1/
      routes/
        users.py
      deps.py          # get_db, get_current_user
      schemas.py       # Pydantic models
  core/
    config.py          # pydantic-settings
    security.py
  models/
  services/            # business logic — keep routes thin
```

## Per-Endpoint Checklist

- [ ] Pydantic request + response models
- [ ] Auth dependency if protected
- [ ] Rate limiting on public/sensitive routes
- [ ] Integration test with TestClient/httpx
- [ ] OpenAPI docs accurate
- [ ] Pagination on list endpoints
- [ ] 404/403/422 handled explicitly

## Async Patterns

- Use `async def` for I/O-bound handlers
- `asyncio.gather` for parallel independent fetches
- Background tasks for fire-and-forget (with retry queue for critical work)
- Connection pooling for DB and HTTP clients

## Scripts (aitmpl)

```bash
# Reference patterns in installed skills
.claude/skills/fastapi-pro/SKILL.md
.claude/skills/python-pro/SKILL.md
```

## Collaborate With

- **LLM Developer** — AI endpoints, streaming, tool calling
- **Tester** — pytest fixtures, API contract tests
- **DevOps** — Docker, health checks, deploy
- **Real Engineer** — push back on sync bottlenecks and missing validation
