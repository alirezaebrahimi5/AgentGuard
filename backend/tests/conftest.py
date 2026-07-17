from __future__ import annotations

import os

os.environ.setdefault("AGENTGUARD_DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("AGENTGUARD_SEED_DEMO", "false")
os.environ.setdefault("AGENTGUARD_SEED_MOCK", "false")
os.environ.setdefault("AGENTGUARD_RATE_LIMIT_ENABLED", "false")
os.environ.setdefault("AGENTGUARD_INTEGRATIONS_MODE", "mock")
os.environ.setdefault("AGENTGUARD_HASH_API_KEYS", "false")

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel

import app.db as db_module
from app.main import app
from app.models import (  # noqa: F401 — register all tables for create_all
    AuditLog,
    Membership,
    NotificationChannel,
    RunIdempotency,
    User,
    Workspace,
)
from app.security import generate_api_key

TEST_API_KEY = "agk_test_key"


@pytest_asyncio.fixture
async def client():
    # Fresh in-memory DB per test, shared across the connection pool.
    engine = create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)

    # Point the app's db module at the test engine/session.
    db_module.engine = engine
    db_module.async_session_factory = session_factory

    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)

    async with session_factory() as session:
        session.add(User(email="test@agentguard.dev", api_key=TEST_API_KEY))
        session.add(User(email="invitee@agentguard.dev", api_key="agk_invitee_key"))
        session.add(User(email="viewer@agentguard.dev", api_key="agk_viewer_key"))
        await session.commit()

    # Disable lifespan (it would re-init a different DB); drive the app directly.
    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        headers={"X-API-Key": TEST_API_KEY},
    ) as ac:
        yield ac

    await engine.dispose()


@pytest.fixture
def auth_headers():
    return {"X-API-Key": TEST_API_KEY}
