"""Tests for local spool retry."""

from __future__ import annotations

from pathlib import Path

from agentguard.spool import enqueue, flush, pending, rewrite


def test_spool_enqueue_and_flush(tmp_path: Path):
    path = tmp_path / "spool.jsonl"
    enqueue({"agent_id": "a1", "output": {}}, path=path)
    assert len(pending(path=path)) == 1

    def ok(_payload):
        return True

    assert flush(ok, path=path) == 1
    assert pending(path=path) == []

    enqueue({"x": 1}, path=path)
    rewrite([], path=path)
    assert pending(path=path) == []
