from __future__ import annotations

import csv
import io

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.models import User
from app.schemas.common import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, Page, build_page
from app.schemas.ops import AuditLogRead
from app.security import get_current_user
from app.services import audit as audit_service

router = APIRouter()


@router.get("", response_model=Page[AuditLogRead], summary="List audit log entries")
async def list_audit(
    action: str | None = Query(default=None),
    limit: int = Query(default=DEFAULT_PAGE_SIZE, ge=1, le=MAX_PAGE_SIZE),
    offset: int = Query(default=0, ge=0),
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> Page[AuditLogRead]:
    logs, total = await audit_service.list_logs(
        session, user.id, action=action, limit=limit, offset=offset
    )
    return build_page(
        [AuditLogRead.model_validate(x) for x in logs],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/export", summary="Export audit log as CSV")
async def export_audit(
    user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
) -> StreamingResponse:
    logs, _ = await audit_service.list_logs(session, user.id, limit=500)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "actor_email", "action", "resource_type", "resource_id", "created_at"])
    for x in logs:
        writer.writerow([x.id, x.actor_email, x.action, x.resource_type, x.resource_id or "", x.created_at])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=audit_log.csv"},
    )
