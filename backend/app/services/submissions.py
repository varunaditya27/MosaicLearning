from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.clients.engine import EngineClient
from app.errors import ProblemError
from app.ids import new_id
from app.models import Content, ContentVersion, Lecture, Review, User
from app.schemas.content import ReviewOut
from app.schemas.submissions import SubmitMaterialsRequest
from app.services.content import review_out
from app.config import Settings
from app.services.materials import TEXT_FORMATS, keep_pdf, pdf_path, title_of


def _saved(db: Session, teacher: User, job_id: str) -> list[tuple[Review, Content]]:
    """What was saved for a job, in the order it was made, each content item with its latest review."""
    contents = db.scalars(select(Content).where(Content.owner_id == teacher.id, Content.source["job_id"].astext == job_id)
                          .order_by(Content.created_at, Content.id)).all()
    latest = {r.content_id: r for r in db.scalars(select(Review).where(Review.content_id.in_([c.id for c in contents]))
                                                  .order_by(Review.created_at, Review.id))}
    return [(latest[c.id], c) for c in contents]


def _out(rows: list[tuple[Review, Content]]) -> list[ReviewOut]:
    return [review_out(r, c) for r, c in rows]


def submit(db: Session, teacher: User, body: SubmitMaterialsRequest, engine: EngineClient,
           settings: Settings) -> tuple[list[ReviewOut], bool]:
    """Save a finished job's text materials as drafts. Saving again returns what is already there; the second value
    is whether anything new was saved. The materials come from the generation service, not from the client, so the
    AI review result cannot be edited on the way."""
    if saved := _saved(db, teacher, body.job_id):
        return _out(saved), False
    job = engine.get_job(body.job_id)
    if job.get("status") != "completed":
        raise ProblemError(409, "conflict", "That job has not finished.")
    materials = [m for m in job["result"]["materials"] if m["format"] in TEXT_FORMATS]
    if not materials:
        raise ProblemError(409, "conflict", "That job has no text material to review. Videos are not reviewed yet.")

    request = job.get("request")
    if not request:
        raise ProblemError(409, "conflict", "That job does not say what it was made from, so it cannot be sent for review.")
    source = {**{k: request[k] for k in ("transcript_text", "grade", "subject", "output_language")}, "job_id": body.job_id}
    reviews = store(db, teacher, materials, source, "draft", engine, settings, lecture_of(engine, db, teacher, body.job_id))
    try:
        db.commit()
    except IntegrityError:  # a second submission of the same job got in between the check above and this commit
        db.rollback()
        if saved := _saved(db, teacher, body.job_id):
            return _out(saved), False
        raise
    return [review_out(r, c) for r, c in reviews], True


def lecture_of(engine: EngineClient, db: Session, teacher: User, job_id: str) -> str | None:
    """The teacher's lecture a studio job was made from, if any, so the material stays linked to it."""
    owned = set(db.scalars(select(Lecture.id).where(Lecture.owner_id == teacher.id)))
    if not owned:
        return None
    return next((v["id"] for v in engine.lectures() if v["id"] in owned and v.get("generation_job_id") == job_id), None)


def store(db: Session, teacher: User, materials: list[dict], source: dict, status: str, engine: EngineClient,
          settings: Settings, lecture_id: str | None = None) -> list[tuple[Review, Content]]:
    """Each material as a content item with version 1 and a review in `status`. Not committed: the caller does that."""
    # The quiz borrows its name from the deck, whose title is the plainest of the three.
    named = sorted((m for m in materials if m["format"] != "quiz"), key=lambda m: m["format"] != "slides")
    base = next((t for m in named if (t := title_of(m))), source["subject"].title())
    reviews = []
    for material in materials:
        content = Content(id=new_id("cnt"), owner_id=teacher.id, origin="lecture_derived", format=material["format"],
                          title=f"Quiz: {base}" if material["format"] == "quiz" else title_of(material) or base,
                          source=source, lecture_id=lecture_id)
        version_id = new_id("ver")
        version = ContentVersion(id=version_id, content_id=content.id, version_number=1, source="generated",
                                 material=keep_pdf(material, content.id, version_id, engine, settings, source["grade"], source["subject"]))
        review = Review(id=new_id("rev"), teacher_id=teacher.id, content_id=content.id, version_id=version.id,
                        status=status, ai_review_passed=material["review"]["passed"])
        db.add(content)
        db.flush()  # no ORM relationships, so insert order is ours: content, version, then the review
        db.add(version)
        db.flush()
        db.add(review)
        reviews.append((review, content))
    return reviews


def send(db: Session, teacher: User, job_id: str) -> list[ReviewOut]:
    """Move a job's drafts into the review queue. Sending again changes nothing."""
    rows = _saved(db, teacher, job_id)
    if not rows:
        raise ProblemError(404, "not_found", "Nothing was saved for that job.")
    for review, _ in rows:
        if review.status == "draft":
            review.status = "pending"
    db.commit()
    return _out(rows)


def discard(db: Session, teacher: User, job_id: str, settings: Settings) -> None:
    """Delete a job's drafts, with their PDFs. Once any of it has been sent for review it is the teacher's to decide on."""
    rows = _saved(db, teacher, job_id)
    if not rows:
        raise ProblemError(404, "not_found", "Nothing was saved for that job.")
    if any(review.status != "draft" for review, _ in rows):
        raise ProblemError(409, "conflict", "This was already sent for review.")
    version_ids = db.scalars(select(ContentVersion.id).where(ContentVersion.content_id.in_([c.id for _, c in rows]))).all()
    db.execute(delete(Content).where(Content.id.in_([c.id for _, c in rows])))  # versions and reviews go with them
    db.commit()
    for version_id in version_ids:
        pdf_path(settings, version_id).unlink(missing_ok=True)
