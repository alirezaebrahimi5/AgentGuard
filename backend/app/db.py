"""Async database engine, session factory, and initialization helpers."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncGenerator
from typing import Any

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlmodel import SQLModel

from app.config import get_settings

logger = logging.getLogger("agentguard.db")

settings = get_settings()


def _engine_kwargs() -> dict[str, Any]:
    """Engine options for the configured dialect.

    Pool sizing is meaningless on SQLite — and `pool_size` is rejected outright by its
    default pool class — so the two dialects need genuinely different arguments rather
    than one set with a few values ignored.
    """
    if settings.is_sqlite:
        # The async driver checks thread affinity that does not apply here.
        return {"connect_args": {"check_same_thread": False}}

    return {
        "pool_size": settings.db_pool_size,
        "max_overflow": settings.db_max_overflow,
        "pool_timeout": settings.db_pool_timeout_s,
        "pool_recycle": settings.db_pool_recycle_s,
        # Costs one round trip per checkout and saves the first query after a network
        # blip, a failover, or an idle timeout from failing.
        "pool_pre_ping": settings.db_pool_pre_ping,
    }


engine = create_async_engine(
    settings.database_url,
    echo=settings.db_echo,
    future=True,
    **_engine_kwargs(),
)

async_session_factory = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def wait_for_database() -> None:
    """Block until the database accepts connections, or give up loudly.

    Compose starts the API as soon as Postgres reports healthy, but a managed database
    can still be a few seconds from ready after a restart or failover. Without this the
    API crashes on boot and relies on the restart policy to paper over it, which turns a
    five-second wait into a crash loop in the logs.
    """
    attempts = max(1, settings.db_connect_retries)
    for attempt in range(1, attempts + 1):
        try:
            async with engine.connect():
                if attempt > 1:
                    logger.info("Database reachable after %d attempts.", attempt)
                return
        except (SQLAlchemyError, OSError) as exc:
            if attempt == attempts:
                logger.error(
                    "Database unreachable at %s after %d attempts: %s",
                    settings.database_url_safe,
                    attempts,
                    exc,
                )
                raise
            logger.warning(
                "Database not ready at %s (attempt %d/%d), retrying in %.1fs.",
                settings.database_url_safe,
                attempt,
                attempts,
                settings.db_connect_retry_delay_s,
            )
            await asyncio.sleep(settings.db_connect_retry_delay_s)


async def init_db() -> None:
    """Create tables and patch columns on existing SQLite/Postgres databases."""
    from app import models  # noqa: F401
    from app.migrations import apply_schema_patches

    await wait_for_database()

    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
        await conn.run_sync(apply_schema_patches)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI dependency yielding a scoped async session."""
    async with async_session_factory() as session:
        yield session
