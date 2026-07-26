from __future__ import annotations

import os

# The suite runs on in-memory SQLite by default: no server to start, nothing to clean up.
# Deployments run on Postgres, so `AGENTGUARD_TEST_DATABASE_URL` points the same tests at
# a real one (`make test-postgres`) to catch anything the dialects disagree about.
TEST_DATABASE_URL = os.environ.get("AGENTGUARD_TEST_DATABASE_URL", "sqlite+aiosqlite:///:memory:")
TEST_DB_IS_SQLITE = TEST_DATABASE_URL.startswith("sqlite")

os.environ.setdefault("AGENTGUARD_DATABASE_URL", TEST_DATABASE_URL)
os.environ.setdefault("AGENTGUARD_BOOTSTRAP_OWNER", "false")
os.environ.setdefault("AGENTGUARD_RATE_LIMIT_ENABLED", "false")
# Dev mode is off unless a test turns it on, whatever backend/.env says locally.
os.environ.setdefault("AGENTGUARD_DEV_MODE", "false")
os.environ.setdefault("AGENTGUARD_ALLOW_DEV_MODE_IN_PRODUCTION", "false")
# The cooldown exists to protect real inboxes; it only slows the suite down.
os.environ.setdefault("AGENTGUARD_OTP_REQUEST_COOLDOWN_S", "0")
os.environ.setdefault("AGENTGUARD_INTEGRATIONS_MODE", "mock")
os.environ.setdefault("AGENTGUARD_HASH_API_KEYS", "false")
# The suite must never reach a real provider, even though backend/.env carries a key.
# Tests that exercise the LLM path install a fake via the `fake_llm` fixture.
os.environ.setdefault("AGENTGUARD_LLM_PROVIDER", "none")
os.environ.setdefault("AGENTGUARD_LLM_CACHE_TTL_S", "0")

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool, StaticPool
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
from app.services import platform as platform_service

TEST_API_KEY = "agk_test_key"
OWNER_API_KEY = "agk_owner_key"
ADMIN_PASSWORD = "console-password-1"


@pytest_asyncio.fixture
async def client():
    if TEST_DB_IS_SQLITE:
        # One connection reused across the pool, so an in-memory database survives
        # between checkouts and every session in a test sees the same data.
        engine = create_async_engine(
            TEST_DATABASE_URL,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    else:
        # A shared server cannot be thrown away per test, so the schema is instead
        # dropped and rebuilt around each one. NullPool keeps a test from holding
        # connections open past its own teardown.
        engine = create_async_engine(TEST_DATABASE_URL, poolclass=NullPool)

    session_factory = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)

    # Point the app's db module at the test engine/session.
    db_module.engine = engine
    db_module.async_session_factory = session_factory

    async with engine.begin() as conn:
        if not TEST_DB_IS_SQLITE:
            await conn.run_sync(SQLModel.metadata.drop_all)
        await conn.run_sync(SQLModel.metadata.create_all)

    async with session_factory() as session:
        session.add(User(email="test@agentguard.dev", api_key=TEST_API_KEY))
        session.add(User(email="invitee@agentguard.dev", api_key="agk_invitee_key"))
        session.add(User(email="viewer@agentguard.dev", api_key="agk_viewer_key"))
        from app.security import hash_secret

        session.add(
            User(
                email="owner@agentguard.dev",
                api_key=OWNER_API_KEY,
                is_superuser=True,
                password_hash=hash_secret(ADMIN_PASSWORD),
            )
        )
        await session.commit()

    # Dev mode and other runtime settings are cached in-process; a leftover value from a
    # previous test would leak across the fresh database.
    platform_service.clear_cache()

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


@pytest.fixture
def owner_headers():
    return {"X-API-Key": OWNER_API_KEY}


@pytest_asyncio.fixture
async def admin_headers(client):
    """A real console session, obtained the way the browser gets one.

    Blanks the client's default API key so the token is provably doing the work.
    """
    r = await client.post(
        "/platform/auth/login",
        json={"email": "owner@agentguard.dev", "password": ADMIN_PASSWORD},
    )
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}", "X-API-Key": ""}


class FakeLLMProvider:
    """Scripted provider so LLM-dependent behaviour is testable offline.

    ``json_responses`` / ``text_responses`` are consumed in order; an entry that is an
    exception instance is raised instead of returned, which is how failure paths
    (rate limits, malformed answers) get covered.
    """

    name = "fake"

    def __init__(self, *, json_responses=None, text_responses=None, model="fake-model-1"):
        self.model = model
        self.json_responses = list(json_responses or [])
        self.text_responses = list(text_responses or [])
        self.calls: list[dict] = []

    def supports_model(self, model: str) -> bool:
        return True

    def _next(self, queue, default):
        item = queue.pop(0) if queue else default
        if isinstance(item, Exception):
            raise item
        return item

    async def generate_json(self, *, system, user, schema, temperature=None, model=None):
        from app.ai.base import LLMResponse

        self.calls.append({"kind": "json", "system": system, "user": user})
        data = self._next(
            self.json_responses,
            {"verdict": "pass", "confidence": 0.9, "reason": "Nothing of concern.", "categories": [], "evidence": []},
        )
        return LLMResponse(
            text="", data=data, model=model or self.model,
            prompt_tokens=100, completion_tokens=20, latency_ms=5,
        )

    async def generate_text(self, *, system, user, temperature=None, max_output_tokens=None, model=None):
        from app.ai.base import LLMResponse

        self.calls.append({"kind": "text", "system": system, "user": user})
        text = self._next(self.text_responses, "regenerated answer")
        return LLMResponse(
            text=text, model=model or self.model,
            prompt_tokens=50, completion_tokens=10, latency_ms=5,
        )


@pytest.fixture
def fake_llm():
    """Install a scripted provider for the duration of a test."""
    from app.ai import provider as ai_provider

    created: list[FakeLLMProvider] = []

    def _install(**kwargs) -> FakeLLMProvider:
        ai_provider.reset_provider()
        instance = FakeLLMProvider(**kwargs)
        ai_provider.set_provider(instance)
        created.append(instance)
        return instance

    yield _install
    ai_provider.reset_provider()
