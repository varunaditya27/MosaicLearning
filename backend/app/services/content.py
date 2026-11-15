from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ClassMember, Content, ContentVersion, PublishedMaterial, Review
from app.schemas.content import ContentOut, ContentVersionOut, ReviewOut


def content_out(c: Content) -> ContentOut:
    extra = {"lecture_id": c.lecture_id} if c.lecture_id else {}
    return ContentOut(id=c.id, origin=c.origin, format=c.format, title=c.title, owner_id=c.owner_id,
                      latest_version_number=c.latest_version_number, created_at=c.created_at, **extra)


def version_out(v: ContentVersion) -> ContentVersionOut:
    extra = {"revision_feedback": v.revision_feedback} if v.revision_feedback else {}
    return ContentVersionOut(id=v.id, content_id=v.content_id, version_number=v.version_number, source=v.source,
                             status=v.status, material=v.material, created_at=v.created_at, **extra)


def review_out(r: Review, c: Content) -> ReviewOut:
    extra = {}
    if c.lecture_id:
        extra["lecture_id"] = c.lecture_id
    if r.feedback:
        extra["feedback"] = r.feedback
    return ReviewOut(id=r.id, status=r.status, content_id=r.content_id, version_id=r.version_id, format=c.format,
                     title=c.title, ai_review_passed=r.ai_review_passed, created_at=r.created_at, **extra)


def pinned_for(db: Session, user_id: str, content_id: str) -> PublishedMaterial | None:
    """The published version a student gets for a content item, through the newest of their classes it was shared with."""
    return db.scalars(
        select(PublishedMaterial)
        .join(ClassMember, ClassMember.class_id == PublishedMaterial.class_id)
        .where(PublishedMaterial.content_id == content_id, ClassMember.user_id == user_id)
        .order_by(PublishedMaterial.published_at.desc())
        .limit(1)
    ).first()
