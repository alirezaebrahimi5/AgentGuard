"""Celery worker for heavy background jobs (optional).

Replay, policy evaluation, and LLM judging all run inline in the API so the product
works without Redis. Move work here when it stops fitting in a request — batch
backtests that re-judge thousands of historical runs are the obvious first candidate.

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
