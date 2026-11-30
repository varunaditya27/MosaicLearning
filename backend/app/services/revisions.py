from __future__ import annotations

import hashlib
import logging
import threading

from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from app.clients.ai import AiClient
from app.clients.engine import EngineClient
from app.config import Settings
from app.errors import ProblemError, problem
from app.ids import new_id
from app.models import Content, ContentVersion, Job, Review
from app.schemas.submissions import JobOut
from app.services.generation import follow
from app.services.materials import keep_pdf

log = logging.getLogger(__name__)


def job_out(job: Job) -> JobOut:
    extra = {k: v for k, v in (("conversation_id", job.conversation_id), ("lecture_id", job.lecture_id)) if v}
    return JobOut(id=job.id, type=job.type, status=job.status, stage=job.stage, error=job.error,
                  created_at=job.created_at.isoformat(), updated_at=job.updated_at.isoformat(), **extra)


def request_changes(db: Session, review: Review, feedback: str, key: str, sessions: sessionmaker, engine: EngineClient,
                    settings: Settings, ai: AiClient | None = None) -> Job:
    """Mark the review `changes_requested` and start the job that regenerates this one material with the feedback.
    Sending the same Idempotency-Key and request again returns the same job."""
    fingerprint = hashlib.sha256(f"{review.id}\n{feedback}".encode()).hexdigest()
    same_key = db.scalar(select(Job).where(Job.owner_id == review.teacher_id, Job.idempotency_key == key))
    if same_key:
        if same_key.fingerprint != fingerprint:
            raise ProblemError(409, "idempotency_conflict", "That Idempotency-Key was used for a different request.")
        return same_key
    if review.status != "pending":
        raise ProblemError(409, "conflict", "This review has already been decided.")
    content = db.get(Content, review.content_id)
    if not content.source:
        raise ProblemError(409, "conflict", "This material has no saved source, so it cannot be regenerated.")

    job = Job(id=new_id("job"), owner_id=review.teacher_id, review_id=review.id, idempotency_key=key, fingerprint=fingerprint)
    review.status, review.feedback = "changes_requested", feedback
    db.add(job)
    db.commit()
    threading.Thread(target=_run, args=(sessions, engine, settings, job.id, ai), daemon=True, name=job.id).start()
    return job


def _fail(db: Session, job: Job, review: Review, error: dict) -> None:
    if job.status == "cancelled":
        return
    job.status, job.error = "failed", error
    review.status = "pending"  # the version the students may get is unchanged; the teacher can ask again
    db.commit()


def _regenerate(sessions: sessionmaker, ai: AiClient, job_id: str, content: Content, previous: dict, feedback: str) -> dict | None:
    """The AI service makes the next version from the teacher's feedback: from its curriculum concept, or from its
    lecture transcript with the concepts of the version being revised, so the grounding stays the same."""
    revision = {"previous_body": previous["body"], "feedback": feedback}
    if "concept_id" in content.source:
        body = {k: content.source[k] for k in ("concept_id", "grade", "subject", "output_language")} | {"revision": revision}
        events = ai.generate(content.format, body)
    else:
        body = {k: content.source[k] for k in ("transcript_text", "grade", "subject", "output_language")}
        events = ai.generate("lecture-materials", body | {"formats": [content.format],
                                                          "revision": revision | {"concept_ids": previous.get("concept_ids", [])}})
    data = follow(sessions, job_id, events)
    return data["materials"][0] if data else None


def _run(sessions: sessionmaker, engine: EngineClient, settings: Settings, job_id: str, ai: AiClient | None = None) -> None:
    with sessions() as db:
        job = db.get(Job, job_id)
        review = db.get(Review, job.review_id)
        try:
            job.status, job.stage = "running", "content"
            db.commit()
            content = db.get(Content, review.content_id)
            previous = db.get(ContentVersion, review.version_id)
            if ai is None:
                raise ProblemError(503, "upstream_unavailable", "The AI service is not configured.", retryable=False)
            material = _regenerate(sessions, ai, job_id, content, previous.material, review.feedback)
            db.refresh(job)
            if material is None:
                if job.status == "failed":
                    review.status = "pending"
                    db.commit()
                return
            return _new_version(db, job, review, content, material, engine, settings)
        except ProblemError as exc:
            db.rollback()
            _fail(db, db.get(Job, job_id), db.get(Review, job.review_id), exc.body)
        except Exception:
            log.exception("revision job %s failed", job_id)
            db.rollback()
            _fail(db, db.get(Job, job_id), db.get(Review, job.review_id), problem(500, "internal_error", retryable=True))


def _new_version(db: Session, job: Job, review: Review, content: Content, material: dict, engine: EngineClient,
                 settings: Settings) -> None:
    """Store the regenerated material as the next version, with a new pending review."""
    number = content.latest_version_number + 1
    version_id = new_id("ver")
    version = ContentVersion(id=version_id, content_id=content.id, version_number=number, source="revised",
                             revision_feedback=review.feedback,
                             material=keep_pdf(material, content.id, version_id, engine, settings, content.source["grade"],
                                               content.source["subject"]))
    content.latest_version_number = number
    db.add(version)
    db.flush()
    db.add(Review(id=new_id("rev"), teacher_id=review.teacher_id, content_id=content.id, version_id=version.id,
                  ai_review_passed=material["review"]["passed"]))
    job.status, job.stage = "completed", None
    job.result = {"kind": "content", "items": [{"content_id": content.id, "version_id": version.id, "format": content.format}]}
    db.commit()


def recover(sessions: sessionmaker) -> None:
    """Jobs run inside this process, so any still running when it restarts are lost: fail them as retryable
    (contract) and hand their reviews back to the teacher."""
    with sessions() as db:
        lost = db.scalars(select(Job).where(Job.status.in_(("queued", "running")))).all()
        for job in lost:
            job.status, job.stage = "failed", None
            job.error = problem(500, "internal_error", "The backend restarted while this was running.", retryable=True)
            if job.review_id:
                db.execute(update(Review).where(Review.id == job.review_id, Review.status == "changes_requested").values(status="pending"))
        db.commit()


def cancel(db: Session, job: Job) -> Job:
    """Stop a running job. The thread notices and stops; a cancelled revision hands the review back to the teacher.
    Cancelling a finished job changes nothing."""
    if job.status in ("queued", "running"):
        job.status, job.stage = "cancelled", None
        if job.review_id:
            db.execute(update(Review).where(Review.id == job.review_id, Review.status == "changes_requested").values(status="pending"))
        db.commit()
    return job
