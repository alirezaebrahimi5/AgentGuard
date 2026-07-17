"""API-key authentication with optional bcrypt hashing."""

from __future__ import annotations

import secrets

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.db import get_session
from app.models import User

_BCRYPT_PREFIX = "$2"


def generate_api_key() -> str:
    return f"agk_{secrets.token_urlsafe(32)}"


def hash_api_key(api_key: str) -> str:
    import bcrypt

    return bcrypt.hashpw(api_key.encode(), bcrypt.gensalt()).decode()


def verify_api_key(stored_key: str, stored_hash: str | None, presented: str) -> bool:
    if stored_hash:
        import bcrypt

        try:
            return bcrypt.checkpw(presented.encode(), stored_hash.encode())
        except ValueError:
            return False
    return secrets.compare_digest(stored_key, presented)


def store_api_key_for_user(user: User, api_key: str) -> None:
    settings = get_settings()
    user.api_key = api_key
    if settings.hash_api_keys:
        user.api_key_hash = hash_api_key(api_key)
    else:
        user.api_key_hash = None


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
            detail="Missing API key. Send it as 'X-API-Key' or 'Authorization: Bearer'.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    result = await session.execute(select(User).where(User.api_key == api_key))
    candidates = list(result.scalars().all())
    user: User | None = None
    for candidate in candidates:
        if verify_api_key(candidate.api_key, candidate.api_key_hash, api_key):
            user = candidate
            break
    if user is None:
        # Fallback: scan users with hash (small teams; index by api_key covers most)
        result = await session.execute(select(User).where(User.api_key_hash.is_not(None)))
        for candidate in result.scalars().all():
            if verify_api_key(candidate.api_key, candidate.api_key_hash, api_key):
                user = candidate
                break

    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or inactive API key.",
        )
    return user


async def seed_demo_user(session: AsyncSession) -> User | None:
    """Create a deterministic demo user so the stack is usable out of the box."""
    settings = get_settings()
    if not settings.seed_demo:
        return None

    result = await session.execute(select(User).where(User.email == settings.demo_email))
    existing = result.scalar_one_or_none()
    if existing:
        return existing

    user = User(email=settings.demo_email, api_key=settings.demo_api_key)
    if settings.hash_api_keys:
        user.api_key_hash = hash_api_key(settings.demo_api_key)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def rotate_api_key(session: AsyncSession, user: User) -> str:
    new_key = generate_api_key()
    store_api_key_for_user(user, new_key)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return new_key
