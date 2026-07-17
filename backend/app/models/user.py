from __future__ import annotations

from datetime import datetime
from functools import partial

from sqlmodel import Field, SQLModel

from app.models.base import new_id, utcnow


class User(SQLModel, table=True):
    __tablename__ = "users"

    id: str = Field(default_factory=partial(new_id, "usr"), primary_key=True)
    email: str = Field(index=True, unique=True)
    # Plain key kept for legacy/dev; production uses api_key_hash when hash_api_keys=True.
    api_key: str = Field(index=True, unique=True)
    api_key_hash: str | None = Field(default=None)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=utcnow)
