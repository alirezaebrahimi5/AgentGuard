"""Runtime platform settings, owned by the superuser.

These are operator switches the owner flips from the UI, so they live in the database
rather than the environment — changing one must not require a redeploy. Reads are cached
for a couple of seconds because ``dev_mode`` is consulted on every login request.
"""

from __future__ import annotations

import json
import logging
import time
from typing import Any

from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import PlatformSetting
from app.models.base import utcnow

logger = logging.getLogger("agentguard.platform")

DEV_MODE_KEY = "dev_mode"
ALLOW_SIGNUP_KEY = "allow_signup"
_CACHE_TTL_S = 2.0

_cache: dict[str, tuple[float, Any]] = {}


def _cache_get(key: str) -> Any | None:
    entry = _cache.get(key)
    if entry is None or entry[0] <= time.monotonic():
        return None
    return entry[1]


def _cache_set(key: str, value: Any) -> None:
    _cache[key] = (time.monotonic() + _CACHE_TTL_S, value)


def clear_cache() -> None:
    _cache.clear()


async def get_setting(session: AsyncSession, key: str, default: Any = None) -> Any:
    cached = _cache_get(key)
    if cached is not None:
        return cached
    row = await session.get(PlatformSetting, key)
    if row is None:
        return default
    try:
        value = json.loads(row.value)
    except (TypeError, ValueError):
        value = default
    _cache_set(key, value)
    return value


async def set_setting(session: AsyncSession, key: str, value: Any, *, actor: str = "") -> None:
    row = await session.get(PlatformSetting, key)
    if row is None:
        row = PlatformSetting(key=key)
    row.value = json.dumps(value)
    row.updated_at = utcnow()
    row.updated_by = actor
    session.add(row)
    await session.commit()
    _cache_set(key, value)


async def is_dev_mode(session: AsyncSession) -> bool:
    """True when the platform is in dev mode and the environment permits it.

    The environment check is applied on read, not just on write, so promoting a database
    from staging to production cannot carry a live auth bypass along with it.
    """
    settings = get_settings()
    if not settings.dev_mode_permitted:
        return False
    value = await get_setting(session, DEV_MODE_KEY, default=settings.dev_mode)
    return bool(value)


async def set_dev_mode(session: AsyncSession, enabled: bool, *, actor: str) -> bool:
    settings = get_settings()
    if enabled and not settings.dev_mode_permitted:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Dev mode exposes login codes in API responses and is blocked in production. "
            "Set AGENTGUARD_ALLOW_DEV_MODE_IN_PRODUCTION=true if you accept that risk.",
        )
    await set_setting(session, DEV_MODE_KEY, bool(enabled), actor=actor)
    if enabled:
        logger.warning(
            "DEV MODE ENABLED by %s — login codes are now returned in API responses.", actor
        )
    else:
        logger.info("Dev mode disabled by %s.", actor)
    return bool(enabled)


async def is_signup_allowed(session: AsyncSession) -> bool:
    """True when verifying a code for an unknown address creates an account.

    Unlike dev mode there is no environment veto: open sign-up is a normal way to run a
    product, not a foot-gun that must never reach production.
    """
    value = await get_setting(session, ALLOW_SIGNUP_KEY, default=get_settings().allow_signup)
    return bool(value)


async def set_signup_allowed(session: AsyncSession, enabled: bool, *, actor: str) -> bool:
    await set_setting(session, ALLOW_SIGNUP_KEY, bool(enabled), actor=actor)
    logger.info(
        "Open sign-up %s by %s.", "enabled" if enabled else "disabled (invite-only)", actor
    )
    return bool(enabled)


async def snapshot(session: AsyncSession) -> dict[str, Any]:
    """Everything the owner console shows about platform configuration."""
    settings = get_settings()
    return {
        "dev_mode": await is_dev_mode(session),
        "dev_mode_permitted": settings.dev_mode_permitted,
        "allow_signup": await is_signup_allowed(session),
        "environment": settings.environment,
        "otp_ttl_minutes": settings.otp_ttl_minutes,
        "session_ttl_hours": settings.session_ttl_hours,
        "email_configured": bool(settings.resend_api_key or settings.smtp_host),
        "integrations_mode": settings.integrations_mode,
    }


async def public_auth_config(session: AsyncSession) -> dict[str, Any]:
    """Unauthenticated view for the login screen.

    Both flags are safe to publish: dev_mode is already obvious from the body of any login
    request, and whether sign-up is open is something the screen has to tell people anyway.
    Neither says anything about a specific account.
    """
    return {
        "dev_mode": await is_dev_mode(session),
        "allow_signup": await is_signup_allowed(session),
        "otp_required": True,
    }
