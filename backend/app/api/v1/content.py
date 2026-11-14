from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import current_user
from app.errors import ProblemError
from app.models import ClassMember, Content, ContentVersion, PublishedMaterial, User
from app.schemas.content import ContentDetailOut, ContentOut, ContentVersionOut
from app.services.content import content_out, version_out

router = APIRouter(tags=["content"])


@router.get("/content/{content_id}", response_model=ContentDetailOut, response_model_exclude_unset=True)
def get_content(content_id: str, version_id: str | None = None, user: User = Depends(current_user),
                db: Session = Depends(get_db)) -> ContentDetailOut:
    content = db.get(Content, content_id)
    if content is None:
        raise ProblemError(404, "not_found", "No such content.")
    if content.owner_id == user.id:
        stmt = select(ContentVersion).where(ContentVersion.content_id == content_id)
        stmt = stmt.where(ContentVersion.id == version_id) if version_id else stmt.order_by(ContentVersion.version_number.desc())
        version = db.scalars(stmt.limit(1)).first()
    else:
        pinned = db.scalars(
            select(PublishedMaterial)
            .join(ClassMember, ClassMember.class_id == PublishedMaterial.class_id)
            .where(PublishedMaterial.content_id == content_id, ClassMember.user_id == user.id)
            .order_by(PublishedMaterial.published_at.desc())
            .limit(1)
        ).first()
        if pinned is None:
            raise ProblemError(404, "not_found", "No such content.")
        if version_id:
            raise ProblemError(403, "forbidden", "Students see the published version only.")
        version = db.get(ContentVersion, pinned.version_id)
    if version is None:
        raise ProblemError(404, "not_found", "No such version.")
    return ContentDetailOut(content=content_out(content), version=version_out(version))
