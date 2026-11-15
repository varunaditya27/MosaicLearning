from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import get_db
from app.deps import current_user, get_settings_dep
from app.errors import ProblemError
from app.models import Content, ContentVersion, User
from app.schemas.content import ContentDetailOut, ContentOut, ContentVersionOut
from app.services.content import content_out, pinned_for, version_out
from app.services.materials import pdf_path

router = APIRouter(tags=["content"])


def _visible(db: Session, user: User, content_id: str, version_id: str | None) -> tuple[Content, ContentVersion]:
    """The content and the version this caller may see: the owner's latest (or named) one, or a student's pinned one."""
    content = db.get(Content, content_id)
    if content is None:
        raise ProblemError(404, "not_found", "No such content.")
    if content.owner_id == user.id:
        stmt = select(ContentVersion).where(ContentVersion.content_id == content_id)
        stmt = stmt.where(ContentVersion.id == version_id) if version_id else stmt.order_by(ContentVersion.version_number.desc())
        version = db.scalars(stmt.limit(1)).first()
    else:
        pinned = pinned_for(db, user.id, content_id)
        if pinned is None:
            raise ProblemError(404, "not_found", "No such content.")
        if version_id:
            raise ProblemError(403, "forbidden", "Students see the published version only.")
        version = db.get(ContentVersion, pinned.version_id)
    if version is None:
        raise ProblemError(404, "not_found", "No such version.")
    return content, version


@router.get("/content/{content_id}", response_model=ContentDetailOut, response_model_exclude_unset=True)
def get_content(content_id: str, version_id: str | None = None, user: User = Depends(current_user),
                db: Session = Depends(get_db)) -> ContentDetailOut:
    content, version = _visible(db, user, content_id, version_id)
    return ContentDetailOut(content=content_out(content), version=version_out(version))


@router.get("/content/{content_id}/pdf", response_class=FileResponse)
def get_pdf(content_id: str, version_id: str | None = None, user: User = Depends(current_user),
            db: Session = Depends(get_db), settings: Settings = Depends(get_settings_dep)) -> FileResponse:
    content, version = _visible(db, user, content_id, version_id)
    path = pdf_path(settings, version.id)
    if content.format != "slides" or not path.is_file():
        raise ProblemError(404, "not_found", "This material has no PDF.")
    return FileResponse(path, media_type="application/pdf", filename=f"{content.title}.pdf")
