from __future__ import annotations

from datetime import datetime
from functools import partial
from typing import Any

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel

from app.models.base import new_id, utc_timestamp, utcnow


class PolicyVersion(SQLModel, table=True):
    """Immutable snapshot of a policy each time it changes."""

    __tablename__ = "policy_versions"

    id: str = Field(default_factory=partial(new_id, "pver"), primary_key=True)
    policy_id: str = Field(index=True, foreign_key="policies.id")
    version: int = Field(default=1, index=True)
    name: str
    type: str
    severity: str
    enabled: bool
    config: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    changed_by: str = ""  # user email
    created_at: datetime = Field(default_factory=utcnow, index=True, sa_type=utc_timestamp())


class AuditLog(SQLModel, table=True):
    """Append-only record of state-changing actions."""

    __tablename__ = "audit_logs"

    id: str = Field(default_factory=partial(new_id, "aud"), primary_key=True)
    user_id: str = Field(index=True)
    actor_email: str = ""
    action: str = Field(index=True)  # e.g. policy.create, run.record, channel.delete
    resource_type: str = Field(index=True)
    resource_id: str | None = Field(default=None, index=True)
    metadata_json: dict[str, Any] = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = Field(default_factory=utcnow, index=True, sa_type=utc_timestamp())


class NotificationChannel(SQLModel, table=True):
    __tablename__ = "notification_channels"

    id: str = Field(default_factory=partial(new_id, "chn"), primary_key=True)
    user_id: str = Field(index=True, foreign_key="users.id")
    name: str
    type: str = Field(index=True)  # slack | discord | webhook | email
    target: str = ""  # webhook URL or email address
    enabled: bool = Field(default=True)
    min_severity: str = Field(default="high")  # low | medium | high | critical
    created_at: datetime = Field(default_factory=utcnow, sa_type=utc_timestamp())


class RunIdempotency(SQLModel, table=True):
    """Maps client idempotency keys to recorded runs (dedupe retries)."""

    __tablename__ = "run_idempotency"

    id: str = Field(default_factory=partial(new_id, "idm"), primary_key=True)
    user_id: str = Field(index=True, foreign_key="users.id")
    idempotency_key: str = Field(index=True)
    run_id: str = Field(index=True, foreign_key="runs.id")
    created_at: datetime = Field(default_factory=utcnow, sa_type=utc_timestamp())
