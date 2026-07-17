"""Schema patch tests for persisted SQLite databases."""

from __future__ import annotations

import os

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel

os.environ.setdefault("AGENTGUARD_SEED_DEMO", "false")
os.environ.setdefault("AGENTGUARD_SEED_MOCK", "false")
os.environ.setdefault("AGENTGUARD_RATE_LIMIT_ENABLED", "false")
os.environ.setdefault("AGENTGUARD_INTEGRATIONS_MODE", "mock")
os.environ.setdefault("AGENTGUARD_HASH_API_KEYS", "false")

import app.db as db_module
from app.db import init_db
from app.main import app
from app.models import User


@pytest_asyncio.fixture
async def legacy_db_client(tmp_path):
    """Simulate an old DB file missing columns added after first deploy."""
    db_file = tmp_path / "legacy.db"
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{db_file}",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)

    # Old schema: users without api_key_hash, workspaces without policy_mode
    from sqlalchemy import Column, MetaData, String, Table, create_engine

    sync_engine = create_engine(f"sqlite:///{db_file}")
    meta = MetaData()
    Table(
        "users",
        meta,
        Column("id", String, primary_key=True),
        Column("email", String),
        Column("api_key", String),
        Column("is_active", String),
        Column("created_at", String),
    )
    Table(
        "workspaces",
        meta,
        Column("id", String, primary_key=True),
        Column("owner_user_id", String),
        Column("name", String),
        Column("plan", String),
        Column("audit_retention_days", String),
        Column("created_at", String),
    )
    meta.create_all(sync_engine)
    sync_engine.dispose()

    db_module.engine = engine
    db_module.async_session_factory = session_factory

    await init_db()

    async with session_factory() as session:
        session.add(User(email="legacy@agentguard.dev", api_key="agk_legacy_key"))
        await session.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        headers={"X-API-Key": "agk_legacy_key"},
    ) as ac:
        yield ac

    await engine.dispose()


async def test_init_db_patches_legacy_sqlite_columns(legacy_db_client):
    r = await legacy_db_client.get("/auth/me")
    assert r.status_code == 200
    assert r.json()["email"] == "legacy@agentguard.dev"

    r = await legacy_db_client.get("/workspace")
    assert r.status_code == 200
    body = r.json()
    assert body["policy_mode"] == "enforce"
    assert body["audit_retention_days"] == 90


async def test_init_db_patches_partial_workspace(tmp_path):
    """DB that got policy_mode but not audit_retention_days (partial prior migrate)."""
    db_file = tmp_path / "partial.db"
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{db_file}",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    session_factory = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)

    from sqlalchemy import Column, MetaData, String, Table, create_engine

    sync_engine = create_engine(f"sqlite:///{db_file}")
    meta = MetaData()
    Table(
        "users",
        meta,
        Column("id", String, primary_key=True),
        Column("email", String),
        Column("api_key", String),
        Column("is_active", String),
        Column("created_at", String),
    )
    Table(
        "workspaces",
        meta,
        Column("id", String, primary_key=True),
        Column("owner_user_id", String),
        Column("name", String),
        Column("plan", String),
        Column("policy_mode", String),
        Column("created_at", String),
    )
    meta.create_all(sync_engine)
    sync_engine.dispose()

    db_module.engine = engine
    db_module.async_session_factory = session_factory
    await init_db()

    async with session_factory() as session:
        session.add(User(email="partial@agentguard.dev", api_key="agk_partial_key"))
        await session.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(
        transport=transport,
        base_url="http://test",
        headers={"X-API-Key": "agk_partial_key"},
    ) as client:
        r = await client.get("/workspace")
        assert r.status_code == 200
        assert r.json()["audit_retention_days"] == 90

    await engine.dispose()
