"""Integration mode helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.config import Settings, get_settings


def integrations_mock(settings: Settings | None = None) -> bool:
    s = settings or get_settings()
    return s.integrations_mode.lower() == "mock"


def is_live(settings: Settings | None = None) -> bool:
    return not integrations_mock(settings)


@dataclass
class IntegrationResult:
    """Normalized result from a third-party call."""

    ok: bool
    mock: bool
    provider: str
    message: str = ""
    data: dict[str, Any] | None = None
