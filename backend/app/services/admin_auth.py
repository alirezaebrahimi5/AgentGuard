"""Password login for the platform console.

Deliberately different from customer auth. Customers sign in with an email code, which
cannot be guessed and leaves nothing to steal from the database. The console is a small,
fixed set of operators who need to get in without waiting for a mailbox, so it takes a
password — and a password is the one credential here that a stranger can attack by
guessing, which is why this module is mostly about making guessing expensive:

* bcrypt at rest, so a database dump is not a password list,
* a lockout after a handful of failures, so online guessing stops being viable,
* one indistinguishable error for every failure, so probing tells an attacker nothing,
* sessions scoped to the console, so a stolen one cannot read customer data.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import AuthSession, User
from app.models.base import as_utc, utcnow
from app.models.platform import SCOPE_PLATFORM
from app.security import (
    generate_session_token,
    hash_secret,
    hash_token,
    verify_secret,
)

logger = logging.getLogger("agentguard.admin")

# One message for every failure mode. Whether the address is unknown, the password is
# wrong, or the account is not an admin, the caller learns only "that did not work".
_REJECTED = HTTPException(
    status.HTTP_401_UNAUTHORIZED, "Incorrect email or password."
)


def normalize_email(email: str) -> str:
    return email.strip().lower()


def _locked_for(user: User) -> int:
    if user.locked_until is None:
        return 0
    remaining = (as_utc(user.locked_until) - utcnow()).total_seconds()
    return max(0, int(remaining))


async def _register_failure(session: AsyncSession, user: User) -> None:
    settings = get_settings()
    user.failed_login_attempts += 1
    if user.failed_login_attempts >= settings.admin_max_failed_logins:
        user.locked_until = utcnow() + timedelta(minutes=settings.admin_lockout_minutes)
        user.failed_login_attempts = 0
        logger.warning(
            "Platform admin %s locked for %d minutes after repeated failures.",
            user.email,
            settings.admin_lockout_minutes,
        )
    session.add(user)
    await session.commit()


async def login(
    session: AsyncSession,
    *,
    email: str,
    password: str,
    user_agent: str = "",
) -> tuple[User, str, datetime]:
    """Exchange an email and password for a console session token."""
    settings = get_settings()
    email = normalize_email(email)
    user = (
        await session.execute(select(User).where(User.email == email))
    ).scalar_one_or_none()

    # Deliberately not short-circuited into one condition: each branch is a different
    # reason, and every one of them returns the same thing to the caller.
    if user is None or not user.is_active or not user.is_superuser or not user.password_hash:
        raise _REJECTED

    locked = _locked_for(user)
    if locked:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            f"Too many failed attempts. Try again in {locked}s.",
        )

    if not verify_secret(password, user.password_hash):
        await _register_failure(session, user)
        raise _REJECTED

    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = utcnow()

    token = generate_session_token(SCOPE_PLATFORM)
    expires_at = utcnow() + timedelta(hours=settings.admin_session_ttl_hours)
    session.add(
        AuthSession(
            user_id=user.id,
            token_hash=hash_token(token),
            scope=SCOPE_PLATFORM,
            expires_at=expires_at,
            user_agent=user_agent[:300],
        )
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)

    logger.info("Platform console sign-in by %s.", email)
    return user, token, expires_at


def validate_password(password: str) -> None:
    settings = get_settings()
    if len(password) < settings.admin_password_min_length:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Password must be at least {settings.admin_password_min_length} characters.",
        )
    if password == settings.admin_password:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "That is the default password shipped with AgentGuard. Choose another.",
        )


async def change_password(
    session: AsyncSession,
    *,
    user: User,
    current_password: str,
    new_password: str,
    keep_token_hash: str | None = None,
) -> None:
    """Rotate the console password and drop every other session.

    Changing a password is what someone does when they think it is compromised, so the
    other sessions have to go with it — otherwise the attacker keeps the access.
    """
    if not user.password_hash or not verify_secret(current_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Current password is incorrect.")
    if new_password == current_password:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, "The new password must differ from the current one."
        )
    validate_password(new_password)

    user.password_hash = hash_secret(new_password)
    user.password_changed_at = utcnow()
    user.must_change_password = False
    user.failed_login_attempts = 0
    user.locked_until = None
    session.add(user)

    result = await session.execute(
        select(AuthSession).where(
            AuthSession.user_id == user.id,
            AuthSession.scope == SCOPE_PLATFORM,
            AuthSession.revoked_at.is_(None),
        )
    )
    for record in result.scalars().all():
        if keep_token_hash and record.token_hash == keep_token_hash:
            continue
        record.revoked_at = utcnow()
        session.add(record)
    await session.commit()
    logger.info("Platform admin %s changed their console password.", user.email)


async def set_password(session: AsyncSession, *, user: User, new_password: str) -> None:
    """Give another admin a password, or reset one. Used by the console, not by login."""
    validate_password(new_password)
    user.password_hash = hash_secret(new_password)
    user.password_changed_at = utcnow()
    # Somebody else chose it, so it is a temporary credential by definition.
    user.must_change_password = True
    user.failed_login_attempts = 0
    user.locked_until = None
    session.add(user)
    await revoke_all(session, user.id)
    await session.commit()


async def logout(session: AsyncSession, token: str) -> bool:
    result = await session.execute(
        select(AuthSession).where(
            AuthSession.token_hash == hash_token(token), AuthSession.scope == SCOPE_PLATFORM
        )
    )
    record = result.scalar_one_or_none()
    if record is None or record.revoked_at is not None:
        return False
    record.revoked_at = utcnow()
    session.add(record)
    await session.commit()
    return True


async def revoke_all(session: AsyncSession, user_id: str) -> int:
    result = await session.execute(
        select(AuthSession).where(
            AuthSession.user_id == user_id,
            AuthSession.scope == SCOPE_PLATFORM,
            AuthSession.revoked_at.is_(None),
        )
    )
    records = list(result.scalars().all())
    for record in records:
        record.revoked_at = utcnow()
        session.add(record)
    await session.commit()
    return len(records)
