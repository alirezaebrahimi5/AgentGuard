# LLM & AI Development Skill

Project guide for AI/LLM features. Pair with aitmpl skills below.

| aitmpl Skill | Path | Invoke |
|--------------|------|--------|
| LLM App Patterns | `.claude/skills/llm-app-patterns/` | `/llm-app-patterns` |
| RAG Engineer | `.claude/skills/rag-engineer/` | `/rag-engineer` |
| Pydantic AI | `.claude/skills/pydantic-ai/` | `/pydantic-ai` |
| Senior Prompt Engineer | `.claude/skills/senior-prompt-engineer/` | `/senior-prompt-engineer` |

## Real-Engineer Rules for AI

AI features are **production systems**, not demos. Always include:

- **Structured outputs** — Pydantic models, not free-form JSON parsing
- **Eval harness** — golden dataset before shipping prompt changes
- **Observability** — log prompts (redacted), latency, token usage, errors
- **Cost controls** — token budgets, caching, model routing by task complexity
- **Fallbacks** — degraded mode when LLM or vector DB is down
- **Human-in-the-loop** — for high-stakes actions (payments, deletes, sends)

**Push back on:**
- RAG without retrieval evaluation
- Agents without tool boundaries and timeouts
- Streaming without error recovery
- Prompts in code without versioning
- Sending PII to models without data policy review

## Architecture Patterns

### Simple Q&A
```
User → FastAPI → LLM (structured output) → Response
```

### RAG Pipeline
```
Query → Embed → Retrieve (top-k) → Rerank → Context + Query → LLM → Cite sources
```

### Agent with Tools
```
User → Agent loop → Tool calls (bounded, timeout) → Validate → Response
```

## Implementation Checklist

- [ ] Pydantic schemas for inputs and outputs
- [ ] Prompt templates versioned (file or registry)
- [ ] Retrieval metrics (precision@k, MRR) on eval set
- [ ] Rate limiting and auth on AI endpoints
- [ ] Timeout on every LLM call (30–120s typical)
- [ ] Token/cost logging per request
- [ ] User sees "AI-generated" + edit affordance
- [ ] Tests with mocked LLM responses

## Stack Defaults

| Concern | Default |
|---------|---------|
| Agent framework | Pydantic AI |
| Embeddings | Provider API or sentence-transformers |
| Vector store | pgvector (PostgreSQL) or Qdrant |
| Observability | Langfuse or structured logs |
| Streaming | SSE from FastAPI; `useChat` on frontend |

## Scripts (aitmpl)

```bash
python3 .claude/skills/senior-prompt-engineer/scripts/prompt_optimizer.py
python3 .claude/skills/senior-prompt-engineer/scripts/rag_evaluator.py
```

## Collaborate With

- **Python/FastAPI** — API layer, async streaming
- **React/Next.js** — chat UI, streaming consumption
- **Tester** — eval tests, contract tests with mocks
- **DevOps** — GPU inference, scaling, secrets for API keys
