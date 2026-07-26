"""Download the Python SDK straight from the dashboard.

The package is not published yet, so the alternative is asking users to clone the repo.
Serving a real source distribution keeps the first step to a single ``pip install``.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status

from app.models import User
from app.sdk_package import SdkUnavailable, archive_metadata, get_archive
from app.security import get_current_user

router = APIRouter()


@router.get("/info", summary="SDK version and download metadata")
async def sdk_info(user: User = Depends(get_current_user)) -> dict[str, object]:
    try:
        return archive_metadata()
    except SdkUnavailable as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.get("/download", summary="Download the SDK as an installable sdist")
async def download_sdk(user: User = Depends(get_current_user)) -> Response:
    try:
        archive = get_archive()
    except SdkUnavailable as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc

    return Response(
        content=archive.content,
        media_type="application/gzip",
        headers={
            "Content-Disposition": f'attachment; filename="{archive.filename}"',
            "Content-Length": str(archive.size_bytes),
            # Lets a client skip the transfer when it already holds this exact build.
            "ETag": f'"{archive.sha256}"',
            "X-Checksum-SHA256": archive.sha256,
        },
    )
