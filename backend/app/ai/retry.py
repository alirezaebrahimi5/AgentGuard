"""Retry policy for transient provider failures.

Ported from the Formino Gemini client. Two details matter in production and are easy
to get wrong: honour the provider's own ``retryDelay`` hint when it sends one, and
never retry a 429 faster than the free-tier window resets (~15s) or the retry itself
becomes the thing burning the quota.
"""

from __future__ import annotations

import asyncio
import re
from collections.abc import Awaitable, Callable
from typing import TypeVar

T = TypeVar("T")

_RETRY_IN_S_RE = re.compile(r"(?:retry(?:Delay)?|please retry)[^\d]*(\d+(?:\.\d+)?)\s*s", re.I)
_MIN_429_DELAY_S = 15.0
_MAX_RETRY_DELAY_S = 90.0


def classify_provider_error(exc: BaseException) -> tuple[int, str, bool]:
    """Map a provider exception to ``(status_code, public_message, retryable)``."""
    message = str(exc)
    lower = message.lower()
    if "429" in message or "resource_exhausted" in lower or "quota" in lower:
        return 429, "AI provider is rate limiting requests.", True
    if "failed_precondition" in lower and "location" in lower:
        return 503, "AI provider is not available in this region.", False
    if "api key" in lower or "unauthenticated" in lower or "permission_denied" in lower:
        return 401, "AI provider rejected the API key.", False
    if "503" in message or "unavailable" in lower or "timeout" in lower or "timed out" in lower:
        return 503, "AI provider is temporarily unavailable.", True
    if "500" in message or "internal" in lower:
        return 502, "AI provider returned an internal error.", True
    return 502, "AI provider call failed.", False


def is_retryable_error(exc: BaseException) -> bool:
    if isinstance(exc, (TimeoutError, asyncio.TimeoutError)):
        return True
    status = getattr(exc, "status_code", None) or getattr(exc, "code", None)
    if status in (429, 500, 502, 503, 504):
        return True
    return classify_provider_error(exc)[2]


def parse_retry_delay_s(exc: BaseException | str) -> float | None:
    """Extract the provider's suggested retry delay, in seconds."""
    match = _RETRY_IN_S_RE.search(str(exc))
    if not match:
        return None
    try:
        delay = float(match.group(1))
    except ValueError:
        return None
    return min(delay, _MAX_RETRY_DELAY_S) if delay > 0 else None


def retry_sleep_s(exc: BaseException, *, attempt: int, base_delay_s: float) -> float:
    """Backoff for a 0-based attempt, preferring the provider's own hint."""
    status = classify_provider_error(exc)[0]
    parsed = parse_retry_delay_s(exc)
    delay = parsed if parsed is not None else base_delay_s * (2**attempt)
    if status == 429:
        delay = max(delay, _MIN_429_DELAY_S)
    return min(delay, _MAX_RETRY_DELAY_S)


async def call_with_retry(
    fn: Callable[[], Awaitable[T]],
    *,
    max_retries: int = 2,
    base_delay_s: float = 0.5,
    max_total_delay_s: float = 120.0,
) -> T:
    """Await ``fn``, retrying transient failures up to ``max_retries`` times.

    ``max_total_delay_s`` bounds the cumulative sleep so a request cannot hang past
    the caller's own deadline while waiting out a long provider backoff.
    """
    spent = 0.0
    for attempt in range(max_retries + 1):
        try:
            return await fn()
        except BaseException as exc:  # noqa: BLE001 — re-raised unless retryable
            if not is_retryable_error(exc) or attempt >= max_retries:
                raise
            delay = retry_sleep_s(exc, attempt=attempt, base_delay_s=base_delay_s)
            if spent + delay > max_total_delay_s:
                raise
            spent += delay
            await asyncio.sleep(delay)
    raise RuntimeError("retry loop exited without a result")
