"""Local spool for failed run recordings — retried on next client use."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger("agentguard.spool")

DEFAULT_SPOOL = Path.home() / ".agentguard" / "spool.jsonl"

# A backend outage must not fill the user's disk. Past this many runs the oldest are
# dropped, on the grounds that recent history is the more useful thing to keep.
DEFAULT_MAX_ENTRIES = 1000


def spool_path() -> Path:
    raw = os.getenv("AGENTGUARD_SPOOL_PATH", "")
    return Path(raw) if raw else DEFAULT_SPOOL


def max_entries() -> int:
    raw = os.getenv("AGENTGUARD_SPOOL_MAX_ENTRIES", "")
    try:
        return max(1, int(raw)) if raw else DEFAULT_MAX_ENTRIES
    except ValueError:
        return DEFAULT_MAX_ENTRIES


def is_empty(path: Path | None = None) -> bool:
    """Cheap check used to skip a flush when there is nothing to send.

    ``record_run`` calls this before every single run, so it must not read the file.
    """
    target = path or spool_path()
    try:
        return target.stat().st_size == 0
    except OSError:
        return True


def enqueue(payload: dict[str, Any], path: Path | None = None) -> None:
    target = path or spool_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, default=str) + "\n")
    logger.warning("AgentGuard: run spooled locally at %s", target)
    _trim(target)


def _trim(target: Path) -> None:
    limit = max_entries()
    try:
        rows = pending(target)
    except (OSError, json.JSONDecodeError):
        return
    if len(rows) <= limit:
        return
    dropped = len(rows) - limit
    rewrite(rows[-limit:], target)
    logger.warning(
        "AgentGuard: spool exceeded %d entries; dropped the %d oldest run(s).", limit, dropped
    )


def pending(path: Path | None = None) -> list[dict[str, Any]]:
    target = path or spool_path()
    if not target.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in target.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            # A truncated final line (killed mid-write) should not strand the whole spool.
            logger.warning("AgentGuard: discarding an unreadable spool entry.")
    return rows


def rewrite(entries: list[dict[str, Any]], path: Path | None = None) -> None:
    target = path or spool_path()
    if not entries:
        if target.exists():
            target.unlink()
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as fh:
        for row in entries:
            fh.write(json.dumps(row, default=str) + "\n")


def flush(record_fn, path: Path | None = None) -> int:
    """Retry spooled payloads via ``record_fn(payload) -> success bool``.

    Stops at the first failure and keeps the rest queued: if the backend is still down,
    walking the whole backlog would stall the caller's agent for one timeout per entry.
    """
    target = path or spool_path()
    rows = pending(target)
    if not rows:
        return 0

    sent = 0
    for index, payload in enumerate(rows):
        try:
            if not record_fn(payload):
                rewrite(rows[index:], target)
                return sent
        except Exception:  # noqa: BLE001 — a send failure must never reach the agent
            rewrite(rows[index:], target)
            return sent
        sent += 1

    rewrite([], target)
    return sent
