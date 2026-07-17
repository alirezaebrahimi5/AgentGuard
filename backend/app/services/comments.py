from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import RunComment, User


async def list_comments(
    session: AsyncSession,
    run_id: str,
    *,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[RunComment], int]:
    from sqlalchemy import func

    total = await session.scalar(
        select(func.count()).select_from(RunComment).where(RunComment.run_id == run_id)
    )
    result = await session.execute(
        select(RunComment)
        .where(RunComment.run_id == run_id)
        .order_by(RunComment.created_at.asc())
        .limit(limit)
        .offset(offset)
    )
    return list(result.scalars().all()), int(total or 0)


async def add_comment(session: AsyncSession, user: User, run_id: str, body: str) -> RunComment:
    comment = RunComment(run_id=run_id, user_id=user.id, author_email=user.email, body=body)
    session.add(comment)
    await session.commit()
    await session.refresh(comment)
    return comment
