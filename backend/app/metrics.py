"""Prometheus-style application metrics (in-memory counters)."""

from __future__ import annotations

import threading
from collections import defaultdict

_lock = threading.Lock()
_counters: dict[str, float] = defaultdict(float)


def inc(name: str, value: float = 1.0) -> None:
    with _lock:
        _counters[name] += value


def set_gauge(name: str, value: float) -> None:
    with _lock:
        _counters[name] = value


def snapshot() -> dict[str, float]:
    with _lock:
        return dict(_counters)


def render_prometheus() -> str:
    lines: list[str] = []
    with _lock:
        for key, val in sorted(_counters.items()):
            lines.append(f"# TYPE {key} counter")
            lines.append(f"{key} {val}")
    return "\n".join(lines) + "\n"
