"""Lightweight schema patches for existing SQLite/Postgres DBs.

``create_all`` only creates missing tables; it does not add columns to existing
tables (common after Docker volume persists an older schema), and it never changes
the type of a column that is already there.
"""

from __future__ import annotations

import logging

from sqlalchemy import DateTime, inspect, text
from sqlalchemy.engine import Connection
from sqlmodel import SQLModel

logger = logging.getLogger("agentguard.db")

# table -> list of (column_name, column_ddl_suffix)
# Keep in sync when adding nullable/default columns to existing tables.
SQLITE_PATCHES: dict[str, list[tuple[str, str]]] = {
    "users": [
        ("api_key_hash", "TEXT"),
        ("full_name", "TEXT NOT NULL DEFAULT ''"),
        ("is_superuser", "BOOLEAN NOT NULL DEFAULT 0"),
        ("last_login_at", "TIMESTAMP"),
        ("password_hash", "TEXT"),
        ("password_changed_at", "TIMESTAMP"),
        ("must_change_password", "BOOLEAN NOT NULL DEFAULT 0"),
        ("failed_login_attempts", "INTEGER NOT NULL DEFAULT 0"),
        ("locked_until", "TIMESTAMP"),
    ],
    "workspaces": [
        ("audit_retention_days", "INTEGER NOT NULL DEFAULT 90"),
        ("policy_mode", "TEXT NOT NULL DEFAULT 'enforce'"),
    ],
    # Existing sessions predate the split and were all customer-side.
    "auth_sessions": [("scope", "TEXT NOT NULL DEFAULT 'app'")],
}

# TIMESTAMPTZ, not TIMESTAMP: the app writes timezone-aware datetimes and Postgres
# discards the offset on the way into a naive column.
POSTGRES_PATCHES: dict[str, list[tuple[str, str]]] = {
    "users": [
        ("api_key_hash", "VARCHAR"),
        ("full_name", "VARCHAR NOT NULL DEFAULT ''"),
        ("is_superuser", "BOOLEAN NOT NULL DEFAULT FALSE"),
        ("last_login_at", "TIMESTAMPTZ"),
        ("password_hash", "VARCHAR"),
        ("password_changed_at", "TIMESTAMPTZ"),
        ("must_change_password", "BOOLEAN NOT NULL DEFAULT FALSE"),
        ("failed_login_attempts", "INTEGER NOT NULL DEFAULT 0"),
        ("locked_until", "TIMESTAMPTZ"),
    ],
    "workspaces": [
        ("audit_retention_days", "INTEGER NOT NULL DEFAULT 90"),
        ("policy_mode", "VARCHAR NOT NULL DEFAULT 'enforce'"),
    ],
    "auth_sessions": [("scope", "VARCHAR NOT NULL DEFAULT 'app'")],
}


def _existing_columns(conn: Connection, table: str) -> set[str]:
    if conn.dialect.name == "sqlite":
        rows = conn.execute(text(f"PRAGMA table_info({table})")).fetchall()
        return {row[1] for row in rows}
    insp = inspect(conn)
    if table not in insp.get_table_names():
        return set()
    return {c["name"] for c in insp.get_columns(table)}


def _table_exists(conn: Connection, table: str) -> bool:
    if conn.dialect.name == "sqlite":
        row = conn.execute(
            text("SELECT name FROM sqlite_master WHERE type='table' AND name=:t"),
            {"t": table},
        ).fetchone()
        return row is not None
    return inspect(conn).has_table(table)


def _promote_naive_timestamps(conn: Connection) -> None:
    """Convert Postgres ``timestamp`` columns to ``timestamptz`` where the model wants one.

    The app stores timezone-aware datetimes. A table created before a column was declared
    aware keeps the naive type, and ``create_all`` will not change it — Postgres then
    silently drops the offset on write, so timestamps come back an hour or so out
    depending on the server's timezone.

    Existing values are reinterpreted as UTC rather than as server-local time, because UTC
    is what the application wrote.
    """
    if conn.dialect.name != "postgresql":
        return

    inspector = inspect(conn)
    for table in SQLModel.metadata.sorted_tables:
        if not inspector.has_table(table.name):
            continue
        actual = {c["name"]: c for c in inspector.get_columns(table.name)}
        for column in table.columns:
            if not isinstance(column.type, DateTime) or not column.type.timezone:
                continue
            current = actual.get(column.name)
            if current is None or getattr(current["type"], "timezone", False):
                continue
            stmt = (
                f'ALTER TABLE {table.name} ALTER COLUMN "{column.name}" '
                f'TYPE TIMESTAMP WITH TIME ZONE USING "{column.name}" AT TIME ZONE \'UTC\''
            )
            logger.info("Applying schema patch: %s", stmt)
            conn.execute(text(stmt))


def apply_schema_patches(conn: Connection) -> None:
    patches = SQLITE_PATCHES if conn.dialect.name == "sqlite" else POSTGRES_PATCHES
    for table, columns in patches.items():
        if not _table_exists(conn, table):
            continue
        existing = _existing_columns(conn, table)
        for col_name, col_ddl in columns:
            if col_name in existing:
                continue
            stmt = f"ALTER TABLE {table} ADD COLUMN {col_name} {col_ddl}"
            logger.info("Applying schema patch: %s", stmt)
            conn.execute(text(stmt))

    _promote_naive_timestamps(conn)
