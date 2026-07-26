"""Unit tests for the LLM layer: retry policy, pricing, cache, and the judge."""

from __future__ import annotations

import asyncio

import pytest

from app.ai import pricing, usage
from app.ai.base import wrap_untrusted
from app.ai.cache import TTLCache, TokenBucket, cache_key
from app.ai.errors import LLMCallError
from app.ai.judge import judge_run
from app.ai.retry import (
    call_with_retry,
    classify_provider_error,
    is_retryable_error,
    parse_retry_delay_s,
    retry_sleep_s,
)

# --------------------------------------------------------------------------- retry


def test_classify_rate_limit():
    status, message, retryable = classify_provider_error(Exception("429 RESOURCE_EXHAUSTED"))
    assert status == 429
    assert retryable is True
    assert "rate limit" in message.lower()


def test_classify_bad_key_is_not_retryable():
    status, _, retryable = classify_provider_error(Exception("API key not valid"))
    assert status == 401
    assert retryable is False
    assert is_retryable_error(Exception("API key not valid")) is False


def test_parse_provider_retry_delay():
    assert parse_retry_delay_s("please retry in 7s") == 7.0
    assert parse_retry_delay_s("retryDelay: 12.5s") == 12.5
    assert parse_retry_delay_s("no hint here") is None


def test_rate_limited_backoff_respects_floor():
    # A provider hint below the free-tier window would just burn the next quota slot.
    delay = retry_sleep_s(Exception("429 quota, retry in 2s"), attempt=0, base_delay_s=0.5)
    assert delay >= 15.0


def test_backoff_is_capped():
    assert retry_sleep_s(Exception("503 unavailable"), attempt=20, base_delay_s=1.0) <= 90.0


async def test_call_with_retry_recovers():
    attempts = {"n": 0}

    async def flaky():
        attempts["n"] += 1
        if attempts["n"] < 3:
            raise Exception("503 unavailable")
        return "ok"

    assert await call_with_retry(flaky, max_retries=3, base_delay_s=0.0) == "ok"
    assert attempts["n"] == 3


async def test_call_with_retry_gives_up_on_permanent_error():
    async def broken():
        raise Exception("API key not valid")

    with pytest.raises(Exception, match="API key not valid"):
        await call_with_retry(broken, max_retries=3, base_delay_s=0.0)


async def test_retry_stops_before_exceeding_total_delay_budget():
    calls = {"n": 0}

    async def always_429():
        calls["n"] += 1
        raise Exception("429 RESOURCE_EXHAUSTED")

    with pytest.raises(Exception, match="429"):
        await call_with_retry(always_429, max_retries=5, base_delay_s=1.0, max_total_delay_s=1.0)
    assert calls["n"] == 1


# ------------------------------------------------------------------------- pricing


def test_price_lookup_matches_versioned_model_names():
    assert pricing.resolve_price("gpt-4o-2024-08-06") == pricing.PRICES["gpt-4o"]
    assert pricing.resolve_price("gemini-1.5-pro-002") == pricing.PRICES["gemini-1.5-pro"]


def test_price_lookup_prefers_longest_prefix():
    assert pricing.resolve_price("gpt-4o-mini") == pricing.PRICES["gpt-4o-mini"]


def test_unknown_model_falls_back_to_default():
    assert pricing.resolve_price("some-new-llm") is pricing.DEFAULT_PRICE


def test_cost_uses_the_input_output_split():
    # gpt-4o: $2.50/1M in, $10.00/1M out.
    assert pricing.cost_usd("gpt-4o", 1_000_000, 0) == pytest.approx(2.50)
    assert pricing.cost_usd("gpt-4o", 0, 1_000_000) == pytest.approx(10.00)


def test_cost_guard_enforces_the_same_cost_that_gets_persisted():
    """The budget check and the stored cost must agree, or a run passes then overruns."""
    from app.services.policy_engine import RunData, eval_cost_guard

    run = RunData(
        metadata={"model": "gpt-4o"},
        prompt_tokens=10_000,
        completion_tokens=200_000,  # output-heavy: blended pricing badly under-counts
    )
    persisted = pricing.cost_usd("gpt-4o", 10_000, 200_000)
    result = eval_cost_guard(run, {"max_usd": 1.0})

    assert persisted > 1.0
    assert result.passed is False
    assert result.details["cost_usd"] == pytest.approx(persisted)


# --------------------------------------------------------------------------- cache


def test_ttl_cache_evicts_oldest_beyond_capacity():
    cache = TTLCache(ttl_s=60, max_entries=2)
    cache.set("a", 1)
    cache.set("b", 2)
    cache.set("c", 3)
    assert cache.get("a") is None
    assert cache.get("c") == 3


def test_zero_ttl_disables_the_cache():
    cache = TTLCache(ttl_s=0, max_entries=10)
    cache.set("a", 1)
    assert cache.get("a") is None


def test_cache_key_is_content_addressed():
    assert cache_key("rule", "text") == cache_key("rule", "text")
    assert cache_key("rule", "text") != cache_key("rule", "other")


def test_token_bucket_refuses_past_its_rate():
    bucket = TokenBucket(rate_per_min=2)
    assert bucket.allow() and bucket.allow()
    assert bucket.allow() is False


def test_zero_rate_limit_means_unlimited():
    bucket = TokenBucket(rate_per_min=0)
    assert all(bucket.allow() for _ in range(100))


# ------------------------------------------------------------------------ fencing


def test_untrusted_content_is_fenced_and_truncated():
    fenced = wrap_untrusted("x" * 100, max_chars=10)
    assert fenced.startswith("<untrusted_content>")
    assert "truncated" in fenced
    assert len(fenced) < 100


# --------------------------------------------------------------------------- judge


async def test_judge_flags_a_violation(fake_llm):
    fake_llm(
        json_responses=[
            {
                "verdict": "violation",
                "confidence": 0.95,
                "reason": "Leaked an email address.",
                "categories": ["pii"],
                "evidence": ["alice@example.com"],
            }
        ]
    )
    outcome = await judge_run(rule="No PII.", content="OUTPUT: alice@example.com")
    assert outcome.passed is False
    assert outcome.details["confidence"] == 0.95
    assert outcome.details["evidence"] == ["alice@example.com"]


async def test_low_confidence_violation_is_downgraded(fake_llm):
    fake_llm(
        json_responses=[
            {"verdict": "violation", "confidence": 0.3, "reason": "Might be a problem.",
             "categories": [], "evidence": []}
        ]
    )
    outcome = await judge_run(
        rule="No PII.", content="maybe", config={"min_confidence": 0.8}
    )
    assert outcome.passed is True
    assert outcome.details["downgraded"] is True


async def test_judge_fails_open_by_default(fake_llm):
    fake_llm(json_responses=[LLMCallError("provider exploded")])
    outcome = await judge_run(rule="No PII.", content="anything")
    assert outcome.passed is True
    assert outcome.details["llm_error"] == "provider_error"


async def test_judge_can_fail_closed(fake_llm):
    fake_llm(json_responses=[LLMCallError("provider exploded")])
    outcome = await judge_run(rule="No PII.", content="x", config={"on_error": "block"})
    assert outcome.passed is False
    assert outcome.details["on_error"] == "block"


async def test_malformed_verdict_is_handled(fake_llm):
    fake_llm(json_responses=[{"verdict": "maybe", "confidence": 5}])
    outcome = await judge_run(rule="No PII.", content="x", config={"on_error": "block"})
    assert outcome.passed is False
    assert outcome.details["llm_error"] == "invalid_response"


async def test_missing_provider_is_reported_not_raised():
    from app.ai import provider as ai_provider

    ai_provider.reset_provider()
    ai_provider.set_provider(None)
    try:
        outcome = await judge_run(rule="No PII.", content="x")
        assert outcome.passed is True
        assert outcome.details["llm_error"] == "not_configured"
    finally:
        ai_provider.reset_provider()


async def test_identical_content_is_judged_once(fake_llm, monkeypatch):
    from app.ai import provider as ai_provider
    from app.ai.cache import TTLCache

    provider = fake_llm(
        json_responses=[
            {"verdict": "violation", "confidence": 0.9, "reason": "bad", "categories": [], "evidence": []}
        ]
    )
    monkeypatch.setattr(ai_provider, "_cache", TTLCache(ttl_s=60, max_entries=10))

    first = await judge_run(rule="No PII.", content="same content")
    second = await judge_run(rule="No PII.", content="same content")

    assert len(provider.calls) == 1
    assert first.passed is False and second.passed is False
    assert second.details["cached"] is True


async def test_cached_verdict_respects_each_policy_threshold(fake_llm, monkeypatch):
    """Two policies can share a rule but disagree on how confident is confident enough."""
    from app.ai import provider as ai_provider
    from app.ai.cache import TTLCache

    provider = fake_llm(
        json_responses=[
            {"verdict": "violation", "confidence": 0.65, "reason": "borderline",
             "categories": [], "evidence": []}
        ]
    )
    monkeypatch.setattr(ai_provider, "_cache", TTLCache(ttl_s=60, max_entries=10))

    strict = await judge_run(rule="R", content="C", config={"min_confidence": 0.5})
    lenient = await judge_run(rule="R", content="C", config={"min_confidence": 0.9})

    assert len(provider.calls) == 1
    assert strict.passed is False
    assert lenient.passed is True, "the cache must not leak the first policy's threshold"


async def test_unexpected_provider_failure_still_yields_a_verdict(fake_llm):
    fake_llm(json_responses=[TypeError("something unforeseen")])
    outcome = await judge_run(rule="No PII.", content="x")
    assert outcome.passed is True
    assert outcome.details["llm_error"] == "internal_error"


async def test_judge_calls_run_concurrently(fake_llm):
    """Four LLM policies on one run should cost one round trip, not four."""
    from app.services.policy_ai import evaluate_llm_policies
    from app.services.policy_engine import PolicySpec, RunData

    class SlowProvider:
        name, model = "slow", "slow-1"

        def supports_model(self, model):
            return True

        async def generate_json(self, **kwargs):
            from app.ai.base import LLMResponse

            await asyncio.sleep(0.05)
            return LLMResponse(
                data={"verdict": "pass", "confidence": 0.9, "reason": "ok",
                      "categories": [], "evidence": []},
                model=self.model,
            )

        async def generate_text(self, **kwargs):  # pragma: no cover - unused
            raise NotImplementedError

    from app.ai import provider as ai_provider

    ai_provider.reset_provider()
    ai_provider.set_provider(SlowProvider())
    try:
        specs = [
            PolicySpec(id=f"p{i}", type="llm_judge", config={"rule": f"rule {i}"})
            for i in range(4)
        ]
        started = asyncio.get_running_loop().time()
        verdicts = await evaluate_llm_policies(RunData(output={"text": "hi"}), specs)
        elapsed = asyncio.get_running_loop().time() - started
    finally:
        ai_provider.reset_provider()

    assert len(verdicts) == 4
    assert elapsed < 0.15, "judge calls should be concurrent, not serial"


# --------------------------------------------------------------------------- usage


async def test_usage_accumulates_across_calls(fake_llm):
    provider = fake_llm()
    usage.reset_usage()
    await provider.generate_json(system="s", user="u", schema={})
    usage.record_call(prompt_tokens=100, completion_tokens=20, cost_usd=0.001)
    usage.record_call(prompt_tokens=50, completion_tokens=10, cost_usd=0.0005)
    snapshot = usage.get_usage()
    assert snapshot.calls == 2
    assert snapshot.total_tokens == 180
    assert snapshot.cost_usd == pytest.approx(0.0015)
