"""Exception types for the LLM layer.

Callers distinguish "we never had a provider" (`LLMNotConfigured`) from "the provider
was there and failed" (`LLMCallError`), because the two warrant different operator
action: one is a deployment gap, the other is an incident.
"""

from __future__ import annotations


class LLMError(Exception):
    """Base class for every LLM failure surfaced to callers."""

    status_code: int = 502

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.message = message
        if status_code is not None:
            self.status_code = status_code


class LLMNotConfigured(LLMError):
    """No provider credentials available."""

    status_code = 503


class LLMCallError(LLMError):
    """The provider rejected the call or returned an unusable response."""


class LLMRateLimited(LLMError):
    """Local throttle or provider quota rejected the call."""

    status_code = 429
