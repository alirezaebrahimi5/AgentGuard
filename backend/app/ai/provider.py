"""Provider resolution, shared cache, and throttle.

The judge runs deep inside the run-recording service rather than at an HTTP boundary,
so FastAPI's dependency injection cannot reach it. A lazily built process singleton
with an explicit `set_provider` override keeps that call site simple and still lets
tests swap in a fake.
"""

from __future__ import annotations

import logging
from typing import Any

from app.ai.base import LLMProvider
from app.ai.cache import TTLCache, TokenBucket
from app.ai.errors import LLMNotConfigured
from app.config import Settings, get_settings

logger = logging.getLogger("agentguard.ai")

_provider: LLMProvider | None = None
_provider_ready = False
_cache: TTLCache | None = None
_bucket: TokenBucket | None = None


def build_provider(settings: Settings) -> LLMProvider | None:
    """Construct the configured provider, or None when LLM features are off."""
    name = settings.llm_provider.lower().strip()
    if name in ("", "none", "off", "disabled"):
        return None
    if name == "gemini":
        from app.ai.gemini import GeminiProvider

        try:
            return GeminiProvider(settings)
        except LLMNotConfigured as exc:
            logger.warning("LLM disabled: %s", exc)
            return None
    logger.warning("Unknown AGENTGUARD_LLM_PROVIDER=%r; LLM features disabled.", name)
    return None


def get_provider() -> LLMProvider | None:
    global _provider, _provider_ready
    if not _provider_ready:
        _provider = build_provider(get_settings())
        _provider_ready = True
    return _provider


def require_provider() -> LLMProvider:
    provider = get_provider()
    if provider is None:
        raise LLMNotConfigured(
            "No LLM provider configured. Set AGENTGUARD_LLM_PROVIDER and GOOGLE_API_KEY."
        )
    return provider


def set_provider(provider: LLMProvider | None) -> None:
    """Install a provider explicitly (used by tests and the live smoke suite)."""
    global _provider, _provider_ready
    _provider = provider
    _provider_ready = True


def reset_provider() -> None:
    """Drop the cached provider so the next call re-reads settings."""
    global _provider, _provider_ready, _cache, _bucket
    _provider = None
    _provider_ready = False
    _cache = None
    _bucket = None


def get_cache() -> TTLCache:
    global _cache
    if _cache is None:
        settings = get_settings()
        _cache = TTLCache(
            ttl_s=settings.llm_cache_ttl_s, max_entries=settings.llm_cache_max_entries
        )
    return _cache


def get_bucket() -> TokenBucket:
    global _bucket
    if _bucket is None:
        _bucket = TokenBucket(get_settings().llm_rate_limit_per_min)
    return _bucket


def status() -> dict[str, Any]:
    """Operator-facing snapshot of the AI layer."""
    settings = get_settings()
    provider = get_provider()
    from app.ai.usage import get_usage

    snapshot = get_usage()
    return {
        "provider": settings.llm_provider,
        "model": settings.gemini_model if settings.llm_provider == "gemini" else "",
        "configured": provider is not None,
        "key_present": bool(settings.google_api_key.strip()),
        "features": {
            "llm_judge": provider is not None,
            "replay_regenerate": provider is not None,
        },
        "cache_entries": len(get_cache()),
        "cache_ttl_s": settings.llm_cache_ttl_s,
        "rate_limit_per_min": settings.llm_rate_limit_per_min,
        "rate_limit_available": get_bucket().available,
        "request_usage": {
            "calls": snapshot.calls,
            "cache_hits": snapshot.cache_hits,
            "errors": snapshot.errors,
            "total_tokens": snapshot.total_tokens,
            "cost_usd": snapshot.cost_usd,
        },
    }
