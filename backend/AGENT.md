# Backend Agent

Python 3.12 + FastAPI + Pydantic. **Load `.agent/skills/real-engineer.md` first.**

## Primary Skills

| Guide | aitmpl |
|-------|--------|
| `.agent/skills/python-fastapi.md` | `/python-pro` `/fastapi-pro` `/fastapi-endpoint` |
| `.agent/skills/llm-developer.md` | `/llm-app-patterns` `/rag-engineer` `/pydantic-ai` `/senior-prompt-engineer` |
| `.agent/skills/senior-engineer.md` | `/senior-fullstack` |
| `.agent/skills/tester.md` | `/senior-qa` |
| `.agent/skills/security.md` | — |

## Real-Engineer Defaults

- Pydantic validation on every endpoint — always
- Async I/O; never block the event loop
- Structured errors; never leak stack traces
- Auth on protected routes — even if user didn't ask
- pytest for every changed behavior
- AI endpoints: timeouts, token logging, structured output, fallbacks

## Focus

- Thin routes, fat services (business logic in `services/`)
- SQLAlchemy 2.0 async + Alembic migrations
- Dependency injection for DB, auth, config
- OpenAPI docs accurate and complete
- RAG/LLM: eval harness before shipping prompt changes

## Before Building APIs

1. Define contract: routes, Pydantic models, error codes
2. Plan schema, indexes, migration up/down
3. Write integration tests with httpx/TestClient

## Quality Gate

- [ ] Pydantic models on all inputs/outputs
- [ ] Auth/authz tested
- [ ] Migration reversible
- [ ] Health + ready endpoints
- [ ] No N+1 on list endpoints
- [ ] Integration tests pass
