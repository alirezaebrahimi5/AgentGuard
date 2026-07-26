"""Schema properties that only matter once the app meets a real Postgres.

The default test database is SQLite, which is relaxed about the things Postgres refuses
outright. These check the schema itself rather than any behaviour, so they catch the
mismatch on the normal `make test` run instead of at boot in a deployment.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime
from sqlmodel import SQLModel

import app.models  # noqa: F401 — registers every table on the shared metadata
from app.config import Settings
from app.models.base import as_utc, utc_timestamp, utcnow


def timestamp_columns() -> list[tuple[str, str, DateTime]]:
    return [
        (table.name, column.name, column.type)
        for table in SQLModel.metadata.sorted_tables
        for column in table.columns
        if isinstance(column.type, DateTime)
    ]


def test_there_are_timestamps_to_check():
    """Guards the two tests below from passing because they found nothing."""
    assert len(timestamp_columns()) > 15


def test_every_timestamp_column_keeps_its_timezone():
    """`utcnow()` is timezone-aware and Postgres will not put one in a naive column.

    It fails at insert with "can't subtract offset-naive and offset-aware datetimes",
    which names neither the table nor the column. SQLite accepts either kind, so a new
    model declared as a bare `datetime` looks fine locally and breaks on deploy.
    """
    naive = [
        f"{table}.{column}" for table, column, kind in timestamp_columns() if not kind.timezone
    ]
    assert naive == [], (
        f"These columns would reject an aware datetime on Postgres: {naive}. "
        "Declare them with Field(sa_type=utc_timestamp())."
    )


def test_utc_timestamp_returns_a_fresh_instance():
    """Columns must not share one mutable type object between tables."""
    first, second = utc_timestamp(), utc_timestamp()
    assert first is not second
    assert first.timezone and second.timezone


def test_utcnow_is_aware_and_as_utc_normalises():
    now = utcnow()
    assert now.tzinfo is not None

    # What SQLite hands back: the same instant, minus the tzinfo.
    naive = now.replace(tzinfo=None)
    assert as_utc(naive) == now
    assert as_utc(now) == now


def test_datetime_annotation_is_what_the_models_use():
    """Keeps this file honest if the models ever move away from stdlib datetime."""
    assert any(isinstance(kind, DateTime) for _, _, kind in timestamp_columns())
    assert isinstance(utcnow(), datetime)


# ------------------------------------------------------------------ configuration


def test_postgres_is_the_default_database():
    assert Settings.model_fields["database_url"].default.startswith("postgresql+asyncpg://")


def test_dialect_flags_agree_with_the_url():
    postgres = Settings(database_url="postgresql+asyncpg://u:p@h:5432/db")
    assert postgres.is_postgres and not postgres.is_sqlite

    sqlite = Settings(database_url="sqlite+aiosqlite:///./local.db")
    assert sqlite.is_sqlite and not sqlite.is_postgres


def test_the_password_is_stripped_before_the_url_is_logged():
    """Startup logs the connection string, and a DSN carries a password."""
    settings = Settings(database_url="postgresql+asyncpg://agentguard:hunter2@db.example.com:5432/ag")
    safe = settings.database_url_safe
    assert "hunter2" not in safe
    assert safe == "postgresql+asyncpg://agentguard:***@db.example.com:5432/ag"


def test_redaction_leaves_credential_free_urls_alone():
    for url in (
        "sqlite+aiosqlite:///./agentguard.db",
        "postgresql+asyncpg://localhost:5432/agentguard",
    ):
        assert Settings(database_url=url).database_url_safe == url


def test_redaction_handles_a_password_containing_an_at_sign():
    settings = Settings(database_url="postgresql+asyncpg://user:p@ss@localhost:5432/ag")
    assert "p@ss" not in settings.database_url_safe
    assert settings.database_url_safe.endswith("@localhost:5432/ag")
