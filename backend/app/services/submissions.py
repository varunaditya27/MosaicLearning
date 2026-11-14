from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clients.engine import EngineClient
from app.errors import ProblemError
from app.ids import new_id
from app.models import Content, ContentVersion, Review, User
from app.schemas.content import ReviewOut
from app.schemas.submissions import SubmitMaterialsRequest
from app.services.content import review_out
from app.services.materials import TEXT_FORMATS, clean, title_of


def submit(db: Session, teacher: User, body: SubmitMaterialsRequest, engine: EngineClient) -> list[ReviewOut]:
    """Put a finished job's text materials in the teacher's review queue. The materials come from the generation
    service, not from the client, so the AI review result cannot be edited on the way."""
    if db.scalar(select(Content.id).where(Content.owner_id == teacher.id, Content.source["job_id"].astext == body.job_id)):
        raise ProblemError(409, "conflict", "This job was already sent for review.")
    job = engine.get_job(body.job_id)
    if job.get("status") != "completed":
        raise ProblemError(409, "conflict", "That job has not finished.")
    materials = [m for m in job["result"]["materials"] if m["format"] in TEXT_FORMATS]
    if not materials:
        raise ProblemError(409, "conflict", "That job has no text material to review. Videos are not reviewed yet.")

    source = {**body.source.model_dump(), "job_id": body.job_id}
    # The quiz borrows its name from the deck, whose title is the plainest of the three.
    named = sorted((m for m in materials if m["format"] != "quiz"), key=lambda m: m["format"] != "slides")
    base = next((t for m in named if (t := title_of(m))), body.source.subject.title())
    reviews = []
    for material in materials:
        clean(material)
        content = Content(id=new_id("cnt"), owner_id=teacher.id, origin="lecture_derived", format=material["format"],
                          title=f"Quiz: {base}" if material["format"] == "quiz" else title_of(material) or base, source=source)
        version = ContentVersion(id=new_id("ver"), content_id=content.id, version_number=1, source="generated", material=material)
        review = Review(id=new_id("rev"), teacher_id=teacher.id, content_id=content.id, version_id=version.id,
                        ai_review_passed=material["review"]["passed"])
        db.add(content)
        db.flush()  # no ORM relationships, so insert order is ours: content, version, then the review
        db.add(version)
        db.flush()
        db.add(review)
        reviews.append((review, content))
    db.commit()
    return [review_out(r, c) for r, c in reviews]
