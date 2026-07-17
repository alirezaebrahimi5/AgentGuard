"""Lightweight schema patches for existing SQLite/Postgres DBs.

``create_all`` only creates missing tables; it does not add columns to existing
tables (common after Docker volume persists an older schema).
"""

from __future__ import annotations

import logging

from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection

logger = logging.getLogger("agentguard.db")

# table -> list of (column_name, column_ddl_suffix)
# Keep in sync when adding nullable/default columns to existing tables.
SQLITE_PATCHES: dict[str, list[tuple[str, str]]] = {
    "users": [
        ("api_key_hash", "TEXT"),
    ],
    "workspaces": [
        ("audit_retention_days", "INTEGER NOT NULL DEFAULT 90"),
        ("policy_mode", "TEXT NOT NULL DEFAULT 'enforce'"),
    ],
}

POSTGRES_PATCHES: dict[str, list[tuple[str, str]]] = {
    "users": [
        ("api_key_hash", "VARCHAR"),
    ],
    "workspaces": [
        ("audit_retention_days", "INTEGER NOT NULL DEFAULT 90"),
        ("policy_mode", "VARCHAR NOT NULL DEFAULT 'enforce'"),
    ],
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
