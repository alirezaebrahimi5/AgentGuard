"""TTL cache and throttle for judge calls.

Policy evaluation runs on every recorded run, so an unguarded judge turns a traffic
spike into a quota outage and a bill. Two cheap guards handle that:

* an LRU+TTL cache keyed by content hash — retries and idempotent replays of the same
  payload cost one call, not N;
* a token bucket sized from ``llm_rate_limit_per_min`` that refuses locally instead of
  waiting for the provider to 429.

Both are per-process. Multi-worker deployments get N× the configured ceiling; a Redis
backend would be the fix if that ever matters.
"""

from __future__ import annotations

import hashlib
import time
from collections import OrderedDict
from dataclasses import dataclass
from typing import Any


def cache_key(*parts: str) -> str:
    digest = hashlib.sha256("\x1f".join(parts).encode("utf-8")).hexdigest()
    return digest[:32]


@dataclass
class _Entry:
    value: Any
    expires_at: float


class TTLCache:
    def __init__(self, *, ttl_s: int, max_entries: int) -> None:
        self.ttl_s = ttl_s
        self.max_entries = max_entries
        self._store: OrderedDict[str, _Entry] = OrderedDict()

    def get(self, key: str) -> Any | None:
        if self.ttl_s <= 0:
            return None
        entry = self._store.get(key)
        if entry is None:
            return None
        if entry.expires_at <= time.monotonic():
            self._store.pop(key, None)
            return None
        self._store.move_to_end(key)
        return entry.value

    def set(self, key: str, value: Any) -> None:
        if self.ttl_s <= 0:
            return
        self._store[key] = _Entry(value, time.monotonic() + self.ttl_s)
        self._store.move_to_end(key)
        while len(self._store) > self.max_entries:
            self._store.popitem(last=False)

    def clear(self) -> None:
        self._store.clear()

    def __len__(self) -> int:
        return len(self._store)


class TokenBucket:
    """Refills continuously at ``rate_per_min`` with a burst of one full minute."""

    def __init__(self, rate_per_min: int) -> None:
        self.rate_per_min = rate_per_min
        self._tokens = float(rate_per_min)
        self._updated = time.monotonic()

    def allow(self, cost: float = 1.0) -> bool:
        if self.rate_per_min <= 0:
            return True
        now = time.monotonic()
        self._tokens = min(
            float(self.rate_per_min),
            self._tokens + (now - self._updated) * self.rate_per_min / 60.0,
        )
        self._updated = now
        if self._tokens < cost:
            return False
        self._tokens -= cost
        return True

    @property
    def available(self) -> float:
        return round(self._tokens, 2)
