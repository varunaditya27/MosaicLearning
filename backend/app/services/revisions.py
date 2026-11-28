from __future__ import annotations

import hashlib
import logging
import threading
import time

from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from app.clients.engine import EngineClient
from app.config import Settings
from app.errors import ProblemError, problem
from app.ids import new_id
from app.models import Content, ContentVersion, Job, Review
from app.schemas.submissions import JobOut
from app.services.materials import keep_pdf

log = logging.getLogger(__name__)


def job_out(job: Job) -> JobOut:
    extra = {"conversation_id": job.conversation_id} if job.conversation_id else {}
    return JobOut(id=job.id, type=job.type, status=job.status, stage=job.stage, error=job.error,
                  created_at=job.created_at.isoformat(), updated_at=job.updated_at.isoformat(), **extra)


def request_changes(db: Session, review: Review, feedback: str, key: str, sessions: sessionmaker, engine: EngineClient,
                    settings: Settings) -> Job:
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
    threading.Thread(target=_run, args=(sessions, engine, settings, job.id), daemon=True, name=job.id).start()
    return job


def _fail(db: Session, job: Job, review: Review, error: dict) -> None:
    if job.status == "cancelled":
        return
    job.status, job.error = "failed", error
    review.status = "pending"  # the version the students may get is unchanged; the teacher can ask again
    db.commit()


def _run(sessions: sessionmaker, engine: EngineClient, settings: Settings, job_id: str) -> None:
    with sessions() as db:
        job = db.get(Job, job_id)
        review = db.get(Review, job.review_id)
        try:
            job.status, job.stage = "running", "content"
            db.commit()
            content = db.get(Content, review.content_id)
            previous = db.get(ContentVersion, review.version_id)
            engine_job = engine.start_revision(content.source, content.format, previous.material["body"], review.feedback)
            deadline = time.monotonic() + settings.job_timeout_seconds
            while True:
                db.refresh(job)
                if job.status == "cancelled":
                    return
                view = engine.get_job(engine_job)
                if view["status"] in ("completed", "failed", "cancelled"):
                    break
                if time.monotonic() > deadline:
                    raise ProblemError(503, "upstream_unavailable", "Regenerating took too long.", retryable=True)
                time.sleep(settings.job_poll_seconds)
            if view["status"] != "completed":
                error = view.get("error") or problem(500, "internal_error", "Regenerating did not finish.")
                return _fail(db, job, review, error)

            db.refresh(job)
            if job.status == "cancelled":
                return
            material = view["result"]["materials"][0]
            number = content.latest_version_number + 1
            version_id = new_id("ver")
            version = ContentVersion(id=version_id, content_id=content.id, version_number=number, source="revised",
                                     revision_feedback=review.feedback,
                                     material=keep_pdf(material, content.id, version_id, engine, settings))
            content.latest_version_number = number
            db.add(version)
            db.flush()
            db.add(Review(id=new_id("rev"), teacher_id=review.teacher_id, content_id=content.id, version_id=version.id,
                          ai_review_passed=material["review"]["passed"]))
            job.status, job.stage = "completed", None
            job.result = {"kind": "content", "items": [{"content_id": content.id, "version_id": version.id, "format": content.format}]}
            db.commit()
        except ProblemError as exc:
            db.rollback()
            _fail(db, db.get(Job, job_id), db.get(Review, job.review_id), exc.body)
        except Exception:
            log.exception("revision job %s failed", job_id)
            db.rollback()
            _fail(db, db.get(Job, job_id), db.get(Review, job.review_id), problem(500, "internal_error", retryable=True))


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
