from __future__ import annotations

from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")

DEFAULT_PAGE_SIZE = 25
MAX_PAGE_SIZE = 200


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    limit: int
    offset: int
    page: int = Field(description="1-based current page number")
    pages: int = Field(description="Total number of pages")
    has_next: bool = False
    has_prev: bool = False


class Message(BaseModel):
    detail: str


def build_page(items: list[T], total: int, limit: int, offset: int) -> Page[T]:
    """Build a consistent paginated response envelope."""
    limit = max(1, limit)
    offset = max(0, offset)
    page = offset // limit + 1
    pages = max(1, (total + limit - 1) // limit)
    return Page(
        items=items,
        total=total,
        limit=limit,
        offset=offset,
        page=page,
        pages=pages,
        has_next=offset + limit < total,
        has_prev=offset > 0,
    )
