"""Study material about one concept, made by the AI service: explanation, notes, quiz or slides.

A student's material is private to them (origin `self_generated`). A teacher's also gets a pending review, so it can be
checked and shared with classes like any other material."""

from __future__ import annotations

import hashlib
import logging
import threading

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.clients.ai import AiClient
from app.clients.engine import EngineClient
from app.config import Settings
from app.errors import ProblemError, problem
from app.ids import new_id
from app.models import Content, ContentVersion, Job, Review, User
from app.services.conversations import STAGES
from app.services.materials import keep_pdf, title_of

log = logging.getLogger(__name__)


def start(db: Session, user: User, fmt: str, body: dict, key: str, sessions: sessionmaker, ai: AiClient,
          engine: EngineClient, settings: Settings) -> Job:
    """Start the job. The same Idempotency-Key and request return the same job."""
    fingerprint = hashlib.sha256(f"{fmt}\n{sorted(body.items())}".encode()).hexdigest()
    same_key = db.scalar(select(Job).where(Job.owner_id == user.id, Job.idempotency_key == key))
    if same_key:
        if same_key.fingerprint != fingerprint:
            raise ProblemError(409, "idempotency_conflict", "That Idempotency-Key was used for a different request.")
        return same_key
    job = Job(id=new_id("job"), owner_id=user.id, type="generate", idempotency_key=key, fingerprint=fingerprint)
    db.add(job)
    db.commit()
    threading.Thread(target=_run, args=(sessions, ai, engine, settings, job.id, fmt, body), daemon=True, name=job.id).start()
    return job


def follow(sessions: sessionmaker, job_id: str, events) -> dict | None:
    """Write each stage to the job row and return the result data, or None if the job was cancelled or failed (the row
    then says which). Closing the stream on cancel tells the AI service to stop."""
    with sessions() as db:
        job = db.get(Job, job_id)
        try:
            for event in events:
                db.refresh(job)
                if job.status == "cancelled":
                    return None
                if event["event"] in STAGES:
                    job.stage = STAGES[event["event"]]
                    db.commit()
                elif event["event"] == "error":
                    job.status, job.stage, job.error = "failed", None, event["error"]
                    db.commit()
                    return None
                elif event["event"] == "result":
                    return event["data"]
        finally:
            events.close()
    raise ProblemError(503, "upstream_unavailable", "The AI service stream ended early.", retryable=True)


def _concept_name(ai: AiClient, body: dict) -> str:
    try:
        return ai.get(f"context/{body['concept_id']}", {"grade": body["grade"]})["concept"]["name"]
    except ProblemError:
        return body["concept_id"]


def _run(sessions: sessionmaker, ai: AiClient, engine: EngineClient, settings: Settings, job_id: str, fmt: str, body: dict) -> None:
    try:
        with sessions() as db:
            job = db.get(Job, job_id)
            job.status = "running"
            db.commit()
        data = follow(sessions, job_id, ai.generate(fmt, body))
        if data is None:
            return
        with sessions() as db:
            job = db.get(Job, job_id)
            if job.status == "cancelled":
                return
            owner = db.get(User, job.owner_id)
            material = data["materials"][0]
            title = title_of(material) or _concept_name(ai, body)
            content = Content(id=new_id("cnt"), owner_id=owner.id, origin="self_generated", format=fmt,
                              title=f"Quiz: {title}" if fmt == "quiz" and not title.lower().startswith("quiz") else title,
                              source={k: body[k] for k in ("concept_id", "grade", "subject", "output_language")} | {"job_id": job_id})
            version_id = new_id("ver")
            version = ContentVersion(id=version_id, content_id=content.id, version_number=1, source="generated",
                                     material=keep_pdf(material, content.id, version_id, engine, settings, body["grade"], body["subject"]))
            db.add(content)
            db.flush()
            db.add(version)
            db.flush()
            if owner.role == "teacher":
                db.add(Review(id=new_id("rev"), teacher_id=owner.id, content_id=content.id, version_id=version.id,
                              ai_review_passed=material["review"]["passed"]))
            job.status, job.stage = "completed", None
            job.result = {"kind": "content", "items": [{"content_id": content.id, "version_id": version.id, "format": fmt}]}
            db.commit()
    except ProblemError as exc:
        _fail(sessions, job_id, exc.body)
    except Exception:
        log.exception("generate job %s failed", job_id)
        _fail(sessions, job_id, problem(500, "internal_error", retryable=True))


def _fail(sessions: sessionmaker, job_id: str, error: dict) -> None:
    with sessions() as db:
        job = db.get(Job, job_id)
        if job.status not in ("cancelled", "failed"):
            job.status, job.stage, job.error = "failed", None, error
            db.commit()
