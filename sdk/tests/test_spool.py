"""Tests for local spool retry."""

from __future__ import annotations

from pathlib import Path

from agentguard.spool import DEFAULT_MAX_ENTRIES, enqueue, flush, is_empty, pending, rewrite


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


def test_is_empty_does_not_need_the_file_to_exist(tmp_path: Path):
    path = tmp_path / "spool.jsonl"
    assert is_empty(path) is True
    enqueue({"x": 1}, path=path)
    assert is_empty(path) is False


def test_spool_drops_oldest_entries_past_the_cap(tmp_path: Path, monkeypatch):
    """A long outage must not grow the file until it fills the disk."""
    monkeypatch.setenv("AGENTGUARD_SPOOL_MAX_ENTRIES", "5")
    path = tmp_path / "spool.jsonl"

    for i in range(12):
        enqueue({"n": i}, path=path)

    rows = pending(path=path)
    assert len(rows) == 5
    assert [r["n"] for r in rows] == [7, 8, 9, 10, 11]  # the most recent survive


def test_default_cap_is_applied_when_env_is_unset_or_junk(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("AGENTGUARD_SPOOL_MAX_ENTRIES", "not-a-number")
    from agentguard.spool import max_entries

    assert max_entries() == DEFAULT_MAX_ENTRIES
    monkeypatch.delenv("AGENTGUARD_SPOOL_MAX_ENTRIES")
    assert max_entries() == DEFAULT_MAX_ENTRIES


def test_flush_stops_at_the_first_failure_and_keeps_the_rest(tmp_path: Path):
    """Walking the whole backlog against a down backend would stall the caller."""
    path = tmp_path / "spool.jsonl"
    for i in range(5):
        enqueue({"n": i}, path=path)

    attempts = []

    def fail_on_third(payload):
        attempts.append(payload["n"])
        return payload["n"] < 2

    assert flush(fail_on_third, path=path) == 2
    assert attempts == [0, 1, 2]  # stopped instead of trying all five
    assert [r["n"] for r in pending(path=path)] == [2, 3, 4]


def test_flush_survives_an_exception_from_the_send_function(tmp_path: Path):
    path = tmp_path / "spool.jsonl"
    enqueue({"n": 0}, path=path)
    enqueue({"n": 1}, path=path)

    def boom(payload):
        if payload["n"] == 1:
            raise RuntimeError("network gone")
        return True

    assert flush(boom, path=path) == 1
    assert [r["n"] for r in pending(path=path)] == [1]


def test_truncated_line_does_not_strand_the_whole_spool(tmp_path: Path):
    """A process killed mid-write leaves a partial line; the rest must still send."""
    path = tmp_path / "spool.jsonl"
    enqueue({"n": 0}, path=path)
    with path.open("a", encoding="utf-8") as fh:
        fh.write('{"n": 1, "trunc')

    rows = pending(path=path)
    assert [r["n"] for r in rows] == [0]
