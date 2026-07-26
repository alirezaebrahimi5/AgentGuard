# Real LLM Integration (replace mock AI)

Status: in progress
Board tasks: T060–T069

## Problem

AgentGuard shipped its MVP without any model provider. Three things were simulated:

1. **Policy detection** was regex/keyword only — no semantic understanding of jailbreaks,
   toxicity, unsupported claims, or off-policy behaviour.
2. **Replay** copied the recorded output verbatim; changing the model changed nothing but a
   label, so "what would Claude have said?" was unanswerable.
3. **Demo data** was 200 `random.Random(42)` runs seeded on every boot, and the demo agent
   returned hardcoded strings.

## Approach

Port the production Gemini pattern already proven in the Formino codebase
(`formino-backend/ai/`) into AgentGuard, adapted to async FastAPI:

- Single provider (Google Gemini via `google-genai`), server-side key only.
- Native JSON mode with a Pydantic `response_schema`, `thinking_budget=0`.
- Transport retry with provider `retryDelay` parsing and a 429 floor.
- Request-scoped token accounting from `usage_metadata`.

New in AgentGuard on top of that pattern:

- Async-first (`asyncio.to_thread` around the sync SDK) so it fits the FastAPI stack.
- Provider abstraction (`LLMProvider`) so tests inject a fake and never hit the network.
- TTL + in-flight cache and a token-bucket rate limiter around judge calls, because policy
  evaluation sits on the hot path of every recorded run.
- Explicit fail-open/fail-closed choice per policy (`on_error`), since a provider outage
  must not silently allow or silently block every agent run.

## Deliverables

| # | Task | Detail |
|---|------|--------|
| T060 | `app/ai/` package | config, retry, usage, cache, pricing, provider protocol, Gemini provider |
| T061 | Settings | `AGENTGUARD_LLM_*`, accepts bare `GOOGLE_API_KEY` too |
| T062 | `llm_judge` policy | async evaluator, structured verdict, cache, rate limit, fail-open/closed |
| T063 | Policy templates | prompt-injection, brand safety, unsupported claims |
| T064 | Real replay | `regenerate=true` re-executes the prompt on the target model |
| T065 | Real cost | Gemini/GPT/Claude price table; usage metadata drives tokens + USD |
| T066 | `GET /ai/status` | provider, model, configured, cache/usage counters |
| T067 | Mock off by default | `seed_mock` defaults to false; `make seed` still available |
| T068 | SDK + example | SDK defers `llm_judge` to server; `examples/demo_agent.py` calls Gemini |
| T069 | Frontend | replay regenerate toggle, AI status card, `llm_judge` rule builder |

## Decisions

- **Fail-open by default.** `on_error: "allow"` — a Gemini outage degrades detection but does
  not halt production agents. Set `on_error: "block"` on critical policies.
- **Judge verdicts are cached** by `sha256(model + rule + text)` for `llm_cache_ttl_s`
  (default 300s). Identical retried runs cost one call, not N.
- **Deterministic policies run first.** If a regex/cost policy already blocks a run, the LLM
  judge still runs (verdicts are independent), but the cheap layer means most traffic is
  judged on cached or short text.
- **No streaming.** Judge and replay both need a complete structured answer.
