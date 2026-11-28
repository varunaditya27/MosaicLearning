"""Lectures, as the teacher sees them. The content engine stores the audio and transcript and runs transcription; the
backend decides who may see and change each lecture, and turns a transcript into reviews for a class."""

from __future__ import annotations

import hashlib
import logging
import threading
import time

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.clients.engine import EngineClient
from app.config import Settings
from app.errors import ProblemError, problem
from app.ids import new_id
from app.models import Class, Job, Lecture, User
from app.services.submissions import store

log = logging.getLogger(__name__)
# The contract's Lecture fields, plus the studio's own (P29). Anything else the engine keeps stays inside it.
FIELDS = ("id", "title", "status", "progress", "message", "model", "language", "duration_seconds", "quality_flag",
          "overall_confidence", "error", "transcript_edited", "created_at", "speakers_detected", "generation_job_id",
          "results_save_failed")


def lecture_out(view: dict) -> dict:
    return {k: view[k] for k in FIELDS if view.get(k) is not None}


def owned(db: Session, lecture_id: str, teacher: User) -> Lecture:
    lecture = db.get(Lecture, lecture_id)
    if lecture is None or lecture.owner_id != teacher.id:
        raise ProblemError(404, "not_found", "No such lecture.")
    return lecture


def list_for(db: Session, teacher: User, engine: EngineClient) -> list[dict]:
    mine = set(db.scalars(select(Lecture.id).where(Lecture.owner_id == teacher.id)))
    return [lecture_out(v) for v in engine.lectures() if v["id"] in mine]


def process(db: Session, teacher: User, lecture: Lecture, body: dict, key: str, sessions: sessionmaker,
            engine: EngineClient, settings: Settings) -> Job:
    """Start the job that makes one pending review per format, for the class's grade and subject."""
    fingerprint = hashlib.sha256(f"{lecture.id}\n{sorted(body.items())}".encode()).hexdigest()
    same_key = db.scalar(select(Job).where(Job.owner_id == teacher.id, Job.idempotency_key == key))
    if same_key:
        if same_key.fingerprint != fingerprint:
            raise ProblemError(409, "idempotency_conflict", "That Idempotency-Key was used for a different request.")
        return same_key
    cls = db.get(Class, body["class_id"])
    if cls is None or cls.owner_id != teacher.id:
        raise ProblemError(404, "not_found", "No such class.")
    if engine.lecture(lecture.id)["status"] != "transcribed":
        raise ProblemError(409, "conflict", "The lecture has no transcript yet.")
    text = engine.transcript(lecture.id)["effective_text"]
    request = {"transcript_text": text, "grade": cls.grade, "subject": cls.subject,
               "output_language": body["output_language"], "formats": body["formats"]}
    job = Job(id=new_id("job"), owner_id=teacher.id, type="lecture_materials", lecture_id=lecture.id,
              idempotency_key=key, fingerprint=fingerprint)
    db.add(job)
    db.commit()
    threading.Thread(target=_run, args=(sessions, engine, settings, job.id, request), daemon=True, name=job.id).start()
    return job


def _run(sessions: sessionmaker, engine: EngineClient, settings: Settings, job_id: str, request: dict) -> None:
    with sessions() as db:
        job = db.get(Job, job_id)
        try:
            job.status, job.stage = "running", "content"
            db.commit()
            engine_job = engine.start_job(request)
            deadline = time.monotonic() + settings.job_timeout_seconds
            while True:
                db.refresh(job)
                if job.status == "cancelled":
                    return
                view = engine.get_job(engine_job)
                if view["status"] in ("completed", "failed", "cancelled"):
                    break
                if time.monotonic() > deadline:
                    raise ProblemError(503, "upstream_unavailable", "Making the materials took too long.", retryable=True)
                time.sleep(settings.job_poll_seconds)
            if view["status"] != "completed":
                raise ProblemError(503, "upstream_unavailable", "The materials could not be made.", retryable=True)
            teacher = db.get(User, job.owner_id)
            source = {k: request[k] for k in ("transcript_text", "grade", "subject", "output_language")} | {"job_id": engine_job}
            rows = store(db, teacher, view["result"]["materials"], source, "pending", engine, settings, job.lecture_id)
            job.status, job.stage = "completed", None
            job.result = {"kind": "content", "items": [{"content_id": c.id, "version_id": r.version_id, "format": c.format}
                                                       for r, c in rows]}
            db.commit()
        except ProblemError as exc:
            db.rollback()
            _fail(db, job_id, exc.body)
        except Exception:
            log.exception("lecture job %s failed", job_id)
            db.rollback()
            _fail(db, job_id, problem(500, "internal_error", retryable=True))


def _fail(db: Session, job_id: str, error: dict) -> None:
    job = db.get(Job, job_id)
    if job.status != "cancelled":
        job.status, job.stage, job.error = "failed", None, error
        db.commit()
