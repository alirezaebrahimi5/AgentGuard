"""Email one-time-code login.

The only way a human authenticates. A code is six digits, hashed with bcrypt at rest,
valid for a short window, single-use, and capped at a handful of attempts. Verifying it
mints an opaque session token that the dashboard sends as a bearer credential.
"""

from __future__ import annotations

import logging
import secrets
from datetime import datetime, timedelta
from typing import Any

from fastapi import BackgroundTasks, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.integrations.email import get_email_provider
from app.models import AuthSession, LoginCode, User
from app.models.base import as_utc, utcnow
from app.security import generate_session_token, hash_secret, hash_token, verify_secret
from app.services import platform as platform_service

logger = logging.getLogger("agentguard.auth")


def normalize_email(email: str) -> str:
    return email.strip().lower()


def _generate_code(length: int) -> str:
    upper = 10**length
    return str(secrets.randbelow(upper)).zfill(length)


async def _deliver_code(email: str, code: str, ttl_minutes: int) -> None:
    """Send the code. Failures are logged, never surfaced to the caller."""
    result = await get_email_provider().send(
        to=email,
        subject="Your AgentGuard sign-in code",
        body=(
            f"Your AgentGuard sign-in code is {code}.\n\n"
            f"It expires in {ttl_minutes} minutes. "
            "If you did not request it, ignore this email."
        ),
    )
    if not result.ok:
        logger.error("Login code email to %s failed: %s", email, result.message)


async def _consume(session: AsyncSession, record: LoginCode) -> bool:
    """Atomically mark a code used. False means someone else got there first.

    A read-modify-write here would let two concurrent requests with the same code each
    mint a session. The conditional UPDATE makes the database the arbiter, so exactly one
    caller wins on both SQLite and Postgres.
    """
    result = await session.execute(
        update(LoginCode)
        .where(LoginCode.id == record.id, LoginCode.consumed_at.is_(None))
        .values(consumed_at=utcnow())
    )
    await session.commit()
    return result.rowcount > 0


async def _active_code(session: AsyncSession, email: str) -> LoginCode | None:
    result = await session.execute(
        select(LoginCode)
        .where(LoginCode.email == email, LoginCode.consumed_at.is_(None))
        .order_by(LoginCode.created_at.desc())
    )
    now = utcnow()
    for row in result.scalars().all():
        if as_utc(row.expires_at) > now:
            return row
    return None


async def request_login_code(
    session: AsyncSession,
    *,
    email: str,
    request_ip: str = "",
    background: BackgroundTasks | None = None,
) -> dict[str, Any]:
    """Issue a code and email it.

    The response is identical whether or not the address has an account, so this endpoint
    cannot be used to enumerate users. That means the body carries no delivery result —
    reporting whether an email actually went out would answer exactly the question the
    rest of the design refuses to answer. Sending is also handed to a background task so
    the response time does not depend on whether there was an inbox to send to.

    Dev mode is the deliberate exception: it returns the code so the product can be
    exercised without a mail server.
    """
    settings = get_settings()
    email = normalize_email(email)
    dev_mode = await platform_service.is_dev_mode(session)

    existing = await _active_code(session, email)
    if existing is not None:
        age = (utcnow() - as_utc(existing.created_at)).total_seconds()
        if age < settings.otp_request_cooldown_s:
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                f"A code was already sent. Try again in "
                f"{int(settings.otp_request_cooldown_s - age)}s.",
            )
        # Superseded by the new code below.
        existing.consumed_at = utcnow()
        session.add(existing)

    user = (
        await session.execute(select(User).where(User.email == email))
    ).scalar_one_or_none()

    code = _generate_code(settings.otp_length)
    record = LoginCode(
        email=email,
        code_hash=hash_secret(code),
        expires_at=utcnow() + timedelta(minutes=settings.otp_ttl_minutes),
        request_ip=request_ip,
    )
    session.add(record)
    await session.commit()

    # An unknown address is worth emailing only if verifying the code would actually get
    # them an account. A deactivated one never is — that is the owner's decision to undo.
    if user is not None:
        deliverable = user.is_active
    else:
        deliverable = await platform_service.is_signup_allowed(session)
    if deliverable:
        if background is not None:
            background.add_task(_deliver_code, email, code, settings.otp_ttl_minutes)
        else:
            await _deliver_code(email, code, settings.otp_ttl_minutes)

    response: dict[str, Any] = {
        "sent": True,
        "email": email,
        "expires_in_s": settings.otp_ttl_minutes * 60,
        "dev_mode": dev_mode,
    }
    if dev_mode:
        logger.warning("DEV MODE: returning login code for %s in the API response.", email)
        response["dev_code"] = code
    return response


async def verify_login_code(
    session: AsyncSession,
    *,
    email: str,
    code: str,
    user_agent: str = "",
) -> tuple[User, str, datetime, bool]:
    """Exchange a valid code for a session token.

    Returns the user, the token, its expiry, and whether the account was created by this
    call — the dashboard sends first-time users to onboarding rather than an empty list.
    """
    settings = get_settings()
    email = normalize_email(email)
    record = await _active_code(session, email)

    invalid = HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid or expired code.")
    if record is None:
        raise invalid

    if record.attempts >= settings.otp_max_attempts:
        record.consumed_at = utcnow()
        session.add(record)
        await session.commit()
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many incorrect attempts. Request a new code.",
        )

    if not verify_secret(code.strip(), record.code_hash):
        record.attempts += 1
        session.add(record)
        await session.commit()
        raise invalid

    # Claim the code before doing anything else. Whoever loses this race is told the code
    # is invalid, which by then it is.
    if not await _consume(session, record):
        raise invalid

    user = (
        await session.execute(select(User).where(User.email == email))
    ).scalar_one_or_none()

    # These 403s are deliberately distinguishable from a wrong code. Reaching them means
    # holding a valid code, which outside dev mode means controlling the mailbox, so the
    # caller learns nothing about an address that is not theirs.
    if user is not None and not user.is_active:
        # Never resurrect a deactivated account by signing in. The owner switched it off
        # and only the owner switches it back on.
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "This account is deactivated. Ask the platform owner to re-enable it.",
        )
    if user is None:
        if not await platform_service.is_signup_allowed(session):
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                "No account for this address and sign-up is closed. "
                "Ask the platform owner for access.",
            )
        # The code was emailed to this address and came back, so the mailbox is theirs.
        # That is the whole identity check; there is nothing else to wait for.
        from app.services import platform_users  # circular at module level

        user = await platform_users.provision_signup(session, email=email)
        created = True
    else:
        created = False

    token = generate_session_token()
    expires_at = utcnow() + timedelta(hours=settings.session_ttl_hours)
    session.add(
        AuthSession(
            user_id=user.id,
            token_hash=hash_token(token),
            expires_at=expires_at,
            user_agent=user_agent[:300],
        )
    )
    user.last_login_at = utcnow()
    session.add(user)
    await session.commit()
    await session.refresh(user)

    logger.info("Login succeeded for %s%s.", email, " (new account)" if created else "")
    return user, token, expires_at, created


async def revoke_session(session: AsyncSession, token: str) -> bool:
    result = await session.execute(
        select(AuthSession).where(AuthSession.token_hash == hash_token(token))
    )
    record = result.scalar_one_or_none()
    if record is None or record.revoked_at is not None:
        return False
    record.revoked_at = utcnow()
    session.add(record)
    await session.commit()
    return True


async def revoke_all_sessions(session: AsyncSession, user_id: str) -> int:
    """Kill every live session for a user — used when disabling or deleting them."""
    result = await session.execute(
        select(AuthSession).where(
            AuthSession.user_id == user_id, AuthSession.revoked_at.is_(None)
        )
    )
    records = list(result.scalars().all())
    now = utcnow()
    for record in records:
        record.revoked_at = now
        session.add(record)
    if records:
        await session.commit()
    return len(records)
