"""Credential handling for both machines and humans.

Three kinds of credential reach this module and all resolve to a :class:`User`:

``agk_…``
    A long-lived API key used by the SDK and by agents posting runs.
``ags_…``
    A session token minted by the email one-time-code login, used by the customer
    dashboard. Opaque and revocable, because a human session should be killable
    from the server.
``agp_…``
    A session token minted by the platform console's password login. Same mechanics,
    different surface: it is refused everywhere except ``/platform``.

The last two are separated on purpose. The console and the customer app are different
products with different logins, so a stolen customer session cannot reach the console
and an admin browsing the console is not carrying a credential that reads customer data.
Sessions record which surface they belong to and every resolver checks it.
"""

from __future__ import annotations

import hashlib
import logging
import secrets

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import get_session
from app.models import AuthSession, User
from app.models.base import as_utc, utcnow
from app.models.platform import SCOPE_APP, SCOPE_PLATFORM

logger = logging.getLogger("agentguard.auth")

_BCRYPT_PREFIX = "$2"

API_KEY_PREFIX = "agk_"
SESSION_TOKEN_PREFIX = "ags_"
ADMIN_TOKEN_PREFIX = "agp_"

# Distinct prefixes so a token that turns up in a log or a bug report is immediately
# identifiable, and so the wrong one is rejected before any database work happens.
_PREFIX_FOR_SCOPE = {SCOPE_APP: SESSION_TOKEN_PREFIX, SCOPE_PLATFORM: ADMIN_TOKEN_PREFIX}


def generate_api_key() -> str:
    return f"{API_KEY_PREFIX}{secrets.token_urlsafe(32)}"


def generate_session_token(scope: str = SCOPE_APP) -> str:
    return f"{_PREFIX_FOR_SCOPE[scope]}{secrets.token_urlsafe(32)}"


def hash_token(token: str) -> str:
    """SHA-256 for high-entropy tokens.

    Session tokens carry 256 bits of randomness, so there is nothing to brute force and a
    plain digest is enough — and unlike bcrypt it can be looked up on an index.
    """
    return hashlib.sha256(token.encode()).hexdigest()


def hash_secret(value: str) -> str:
    """bcrypt, for low-entropy secrets such as login codes and admin passwords."""
    import bcrypt

    # bcrypt silently truncates at 72 bytes; hash long inputs first so a long
    # passphrase is not quietly reduced to its opening.
    return bcrypt.hashpw(_bcrypt_input(value), bcrypt.gensalt()).decode()


def verify_secret(value: str, hashed: str) -> bool:
    import bcrypt

    try:
        return bcrypt.checkpw(_bcrypt_input(value), hashed.encode())
    except ValueError:
        return False


def _bcrypt_input(value: str) -> bytes:
    raw = value.encode()
    return hashlib.sha256(raw).hexdigest().encode() if len(raw) > 72 else raw


def hash_api_key(api_key: str) -> str:
    import bcrypt

    return bcrypt.hashpw(api_key.encode(), bcrypt.gensalt()).decode()


def api_key_handle(api_key: str) -> str:
    """What goes in the indexed ``users.api_key`` column.

    With hashing on this is a SHA-256 digest, so a database read yields nothing usable —
    an API key carries 256 bits of entropy, which leaves no dictionary to attack. With
    hashing off (local dev, tests) the raw key is stored so it stays greppable.
    """
    return hash_token(api_key) if get_settings().hash_api_keys else api_key


def verify_api_key(stored_key: str, stored_hash: str | None, presented: str) -> bool:
    if secrets.compare_digest(stored_key, hash_token(presented)):
        return True
    if stored_hash:
        # Rows written before keys were stored as digests.
        import bcrypt

        try:
            return bcrypt.checkpw(presented.encode(), stored_hash.encode())
        except ValueError:
            return False
    return secrets.compare_digest(stored_key, presented)


def store_api_key_for_user(user: User, api_key: str) -> None:
    user.api_key = api_key_handle(api_key)
    # Nothing reversible is kept, so there is no second hash to maintain.
    user.api_key_hash = None


async def resolve_session_token(
    session: AsyncSession, token: str, *, scope: str = SCOPE_APP
) -> User | None:
    """Return the user behind a session token, refreshing its last-seen timestamp.

    A token minted for one surface is not valid on the other, so the scope is part of the
    lookup rather than something the caller is trusted to check afterwards.
    """
    result = await session.execute(
        select(AuthSession).where(
            AuthSession.token_hash == hash_token(token), AuthSession.scope == scope
        )
    )
    record = result.scalar_one_or_none()
    if record is None or record.revoked_at is not None:
        return None
    now = utcnow()
    if as_utc(record.expires_at) <= now:
        return None

    user = await session.get(User, record.user_id)
    if user is None or not user.is_active:
        return None
    # A revoked superuser bit must not leave a live console session behind it.
    if scope == SCOPE_PLATFORM and not user.is_superuser:
        return None

    # Cheap enough to skip most writes: only touch the row once a minute.
    if (now - as_utc(record.last_seen_at)).total_seconds() > 60:
        record.last_seen_at = now
        session.add(record)
        await session.commit()
    return user


async def get_current_user(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    authorization: str | None = Header(default=None),
    session: AsyncSession = Depends(get_session),
) -> User:
    api_key = x_api_key
    if not api_key and authorization and authorization.lower().startswith("bearer "):
        api_key = authorization[7:].strip()

    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing credentials. Send an API key as 'X-API-Key', or a session "
            "token as 'Authorization: Bearer'.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if api_key.startswith(ADMIN_TOKEN_PREFIX):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="This is a platform console session. It cannot be used on the "
            "customer API — sign in to the dashboard instead.",
        )

    if api_key.startswith(SESSION_TOKEN_PREFIX):
        user = await resolve_session_token(session, api_key, scope=SCOPE_APP)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session expired or revoked. Sign in again.",
            )
        return user

    user = await _user_for_api_key(session, api_key)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or inactive API key.",
        )
    return user


async def _user_for_api_key(session: AsyncSession, presented: str) -> User | None:
    """Two indexed lookups, never a table scan.

    Current keys are stored as a digest; rows written before that kept the raw key, so
    both handles are checked. Matching on the index instead of scanning matters: the old
    fallback ran bcrypt once per user for every bad key, which is a free denial of
    service against any instance with real signups.
    """
    result = await session.execute(
        select(User).where(User.api_key.in_([hash_token(presented), presented]))
    )
    for candidate in result.scalars().all():
        if verify_api_key(candidate.api_key, candidate.api_key_hash, presented):
            return candidate
    return None


async def bootstrap_owner_user(session: AsyncSession) -> User | None:
    """Ensure the platform owner exists and is a superuser.

    Runs on every boot: an existing account with the owner email is promoted rather than
    duplicated, so pointing ``AGENTGUARD_OWNER_EMAIL`` at a real teammate works.
    """
    settings = get_settings()
    if not settings.bootstrap_owner:
        return None

    result = await session.execute(select(User).where(User.email == settings.owner_email))
    existing = result.scalar_one_or_none()
    if existing:
        if not existing.is_superuser:
            existing.is_superuser = True
            session.add(existing)
            await session.commit()
            await session.refresh(existing)
        return existing

    user = User(
        email=settings.owner_email,
        api_key=settings.owner_api_key,
        full_name="Platform owner",
        is_superuser=True,
    )
    store_api_key_for_user(user, settings.owner_api_key)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def bootstrap_admin_password(session: AsyncSession) -> User | None:
    """Give the platform admin a console password on first boot.

    Only ever sets a password that is missing — a running deployment's password is never
    reset from the environment, or anyone who can edit the env file could take the
    console without knowing the current one. Because the shipped default is public
    knowledge, the account is flagged to force a change at first sign-in.
    """
    settings = get_settings()
    if not settings.bootstrap_owner:
        return None

    email = settings.platform_admin_email
    result = await session.execute(select(User).where(User.email == email))
    admin = result.scalar_one_or_none()
    if admin is None:
        admin = User(
            email=email,
            api_key=generate_api_key(),
            full_name="Platform admin",
            is_superuser=True,
        )
        store_api_key_for_user(admin, admin.api_key)
    if not admin.is_superuser:
        admin.is_superuser = True
    if admin.password_hash:
        return admin

    if settings.is_production and settings.admin_password_is_default:
        # Refusing to set it is the safe failure: the console simply has no password
        # login until someone supplies one, rather than shipping a known one.
        logger.error(
            "Refusing to bootstrap the platform admin with the shipped default password "
            "in production. Set AGENTGUARD_ADMIN_PASSWORD to a real secret."
        )
        return None

    admin.password_hash = hash_secret(settings.admin_password)
    admin.password_changed_at = utcnow()
    admin.must_change_password = settings.admin_password_is_default
    session.add(admin)
    await session.commit()
    await session.refresh(admin)

    if settings.admin_password_is_default:
        logger.warning(
            "Platform admin %s created with the DEFAULT password. It must be changed at "
            "first sign-in and will not work in production.",
            email,
        )
    return admin


async def require_platform_admin(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    authorization: str | None = Header(default=None),
    session: AsyncSession = Depends(get_session),
) -> User:
    """Gate for the platform console.

    Accepts a console session token, or a superuser API key so the console can still be
    driven from a script. It deliberately does *not* accept a customer session token:
    that credential belongs to the other product, and the whole point of the split is
    that holding one does not get you the other.
    """
    presented = x_api_key
    if not presented and authorization and authorization.lower().startswith("bearer "):
        presented = authorization[7:].strip()

    if not presented:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sign in to the platform console.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if presented.startswith(ADMIN_TOKEN_PREFIX):
        user = await resolve_session_token(session, presented, scope=SCOPE_PLATFORM)
        if user is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Console session expired or revoked. Sign in again.",
            )
        return user

    if presented.startswith(SESSION_TOKEN_PREFIX):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="A dashboard session cannot open the platform console. "
            "Sign in with your admin password.",
        )

    user = await _user_for_api_key(session, presented)
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or inactive API key."
        )
    if not user.is_superuser:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Platform owner access required."
        )
    return user


# Kept so existing imports and any external callers keep working.
require_superuser = require_platform_admin


async def rotate_api_key(session: AsyncSession, user: User) -> str:
    new_key = generate_api_key()
    store_api_key_for_user(user, new_key)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return new_key
