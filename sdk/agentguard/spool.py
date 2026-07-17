"""Local spool for failed run recordings — retried on next client use."""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger("agentguard.spool")

DEFAULT_SPOOL = Path.home() / ".agentguard" / "spool.jsonl"


def spool_path() -> Path:
    raw = os.getenv("AGENTGUARD_SPOOL_PATH", "")
    return Path(raw) if raw else DEFAULT_SPOOL


def enqueue(payload: dict[str, Any], path: Path | None = None) -> None:
    target = path or spool_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(payload, default=str) + "\n")
    logger.warning("AgentGuard: run spooled locally at %s", target)


def pending(path: Path | None = None) -> list[dict[str, Any]]:
    target = path or spool_path()
    if not target.exists():
        return []
    rows: list[dict[str, Any]] = []
    for line in target.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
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
    """Retry spooled payloads via ``record_fn(payload) -> success bool``."""
    remaining: list[dict[str, Any]] = []
    sent = 0
    for payload in pending(path):
        try:
            if record_fn(payload):
                sent += 1
            else:
                remaining.append(payload)
        except Exception:
            remaining.append(payload)
    rewrite(remaining, path)
    return sent
