from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi import Response as HttpResponse
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.clients.engine import EngineClient
from app.deps import get_engine, teacher_only
from app.errors import ProblemError
from app.models import Class, Content, ContentVersion, PublishedMaterial, Review, User
from app.models.base import now
from app.schemas.base import Page, ReviewStatus
from app.schemas.content import ClassIdsRequest, ReviewDetailOut, ReviewList, ReviewOut
from app.schemas.submissions import JobOut, RejectRequest, SubmitMaterialsRequest
from app.services.content import review_out, version_out
from app.services.pagination import paginate
from app.services.revisions import job_out, request_changes
from app.services.submissions import discard, send, submit

router = APIRouter(prefix="/teacher", tags=["teacher"])
EXCLUDE = {"response_model_exclude_unset": True}


def _owned_review(db: Session, review_id: str, teacher: User) -> Review:
    review = db.get(Review, review_id)
    if review is None or review.teacher_id != teacher.id:
        raise ProblemError(404, "not_found", "No such review.")
    return review


def _owned_classes(db: Session, class_ids: list[str], teacher: User) -> None:
    owned = set(db.scalars(select(Class.id).where(Class.id.in_(class_ids), Class.owner_id == teacher.id)))
    if owned != set(class_ids):
        raise ProblemError(404, "not_found", "One of those classes is not yours.")


def _detail(db: Session, review: Review) -> ReviewDetailOut:
    content = db.get(Content, review.content_id)
    version = db.get(ContentVersion, review.version_id)
    published = db.scalars(
        select(PublishedMaterial.class_id).where(
            PublishedMaterial.content_id == review.content_id, PublishedMaterial.version_id == review.version_id
        )
    ).all()
    return ReviewDetailOut(review=review_out(review, content), version=version_out(version), published_class_ids=list(published))


@router.get("/reviews", response_model=Page[ReviewOut], **EXCLUDE)
def list_reviews(status: ReviewStatus | None = None, cursor: str | None = None, limit: int = Query(20, ge=1, le=100),
                 teacher: User = Depends(teacher_only), db: Session = Depends(get_db)) -> dict:
    stmt = select(Review).where(Review.teacher_id == teacher.id)
    stmt = stmt.where(Review.status == status) if status else stmt.where(Review.status != "draft")
    rows, next_cursor = paginate(db, stmt, Review.id, cursor, limit)
    contents = {c.id: c for c in db.scalars(select(Content).where(Content.id.in_([r.content_id for r in rows])))}
    return {"items": [review_out(r, contents[r.content_id]) for r in rows], "next_cursor": next_cursor}


@router.get("/reviews/{review_id}", response_model=ReviewDetailOut, **EXCLUDE)
def get_review(review_id: str, teacher: User = Depends(teacher_only), db: Session = Depends(get_db)) -> ReviewDetailOut:
    return _detail(db, _owned_review(db, review_id, teacher))


@router.post("/reviews/{review_id}/approve", response_model=ReviewDetailOut, **EXCLUDE)
def approve_review(review_id: str, body: ClassIdsRequest, teacher: User = Depends(teacher_only),
                   db: Session = Depends(get_db)) -> ReviewDetailOut:
    review = _owned_review(db, review_id, teacher)
    if review.status != "pending":
        raise ProblemError(409, "conflict", "This review has already been decided.")
    _owned_classes(db, body.class_ids, teacher)
    version = db.get(ContentVersion, review.version_id)
    for class_id in body.class_ids:
        # Pinning replaces any earlier version of the same content in that class.
        db.merge(PublishedMaterial(content_id=review.content_id, class_id=class_id, version_id=version.id, published_at=now()))
    review.status = "approved"
    version.status = "approved"
    db.commit()
    return _detail(db, review)


@router.post("/materials/{content_id}/unpublish", status_code=204)
def unpublish(content_id: str, body: ClassIdsRequest, teacher: User = Depends(teacher_only),
              db: Session = Depends(get_db)) -> HttpResponse:
    content = db.get(Content, content_id)
    if content is None or content.owner_id != teacher.id:
        raise ProblemError(404, "not_found", "No such material.")
    _owned_classes(db, body.class_ids, teacher)
    db.execute(delete(PublishedMaterial).where(
        PublishedMaterial.content_id == content_id, PublishedMaterial.class_id.in_(body.class_ids)))
    db.commit()
    return HttpResponse(status_code=204)


@router.post("/reviews/{review_id}/reject", response_model=JobOut, status_code=202, **EXCLUDE)
def reject_review(review_id: str, body: RejectRequest, request: Request, idempotency_key: UUID = Header(alias="Idempotency-Key"),
                  teacher: User = Depends(teacher_only), db: Session = Depends(get_db),
                  engine: EngineClient = Depends(get_engine)) -> JobOut:
    review = _owned_review(db, review_id, teacher)
    job = request_changes(db, review, body.feedback.strip(), str(idempotency_key), request.app.state.sessions, engine,
                          request.app.state.settings, request.app.state.ai)
    return job_out(job)


@router.post("/submissions", response_model=ReviewList, status_code=201, **EXCLUDE)
def submit_materials(body: SubmitMaterialsRequest, request: Request, response: HttpResponse, teacher: User = Depends(teacher_only),
                     db: Session = Depends(get_db), engine: EngineClient = Depends(get_engine)) -> ReviewList:
    items, created = submit(db, teacher, body, engine, request.app.state.settings)
    if not created:
        response.status_code = 200
    return ReviewList(items=items)


@router.post("/submissions/{job_id}/send", response_model=ReviewList, **EXCLUDE)
def send_submission(job_id: str, teacher: User = Depends(teacher_only), db: Session = Depends(get_db)) -> ReviewList:
    return ReviewList(items=send(db, teacher, job_id))


@router.delete("/submissions/{job_id}", status_code=204)
def discard_submission(job_id: str, request: Request, teacher: User = Depends(teacher_only),
                       db: Session = Depends(get_db)) -> HttpResponse:
    discard(db, teacher, job_id, request.app.state.settings)
    return HttpResponse(status_code=204)
