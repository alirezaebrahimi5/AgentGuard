"""Celery worker for heavy background jobs (optional).

The MVP runs replay/evaluation inline in the API so the product works without
Redis. When replays get expensive (live LLM re-execution, batch backtests), move
that work into these tasks and have the API enqueue instead of executing inline.

Run with:
    celery -A app.worker.celery_app worker --loglevel=info
"""

from __future__ import annotations

from celery import Celery

from app.config import get_settings

settings = get_settings()

celery_app = Celery(
    "agentguard",
    broker=settings.redis_url,
    backend=settings.redis_url,
)
celery_app.conf.update(task_track_started=True, task_time_limit=300)


@celery_app.task(name="agentguard.ping")
def ping() -> str:
    return "pong"
