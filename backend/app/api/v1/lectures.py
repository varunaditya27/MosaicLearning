"""/lectures/*: a teacher's own lectures. See app/services/lectures.py."""

from __future__ import annotations

from typing import Annotated, Literal
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Header, Request, UploadFile
from fastapi import Response as HttpResponse
from pydantic import Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clients.engine import EngineClient
from app.db import get_db
from app.deps import get_engine, teacher_only
from app.errors import ProblemError, validation_error
from app.models import Lecture, User
from app.schemas.base import Request as Body
from app.schemas.classes import CLASS_ID
from app.schemas.submissions import JobOut
from app.services.lectures import lecture_out, list_for, owned, process
from app.services.revisions import job_out

router = APIRouter(prefix="/lectures", tags=["lectures"])
Language = Literal["en", "hi", "kn", "te", "ta"]


class TranscriptEdit(Body):
    text: str = Field(min_length=1, max_length=400_000)


class ProcessRequest(Body):
    class_id: str = Field(pattern=CLASS_ID, max_length=40)
    output_language: Language
    formats: list[Literal["explanation", "notes", "quiz", "slides"]] = Field(min_length=1, max_length=4)


@router.post("/upload", status_code=202)
def upload(audio: Annotated[UploadFile, File()], model: Annotated[Literal["english", "indic"], Form()],
           language: Annotated[Language, Form()], title: Annotated[str, Form(max_length=120)] = "",
           engine_name: Annotated[Literal["indic-conformer", "indic-whisper", "audiox-south"] | None, Form(alias="engine")] = None,
           speaker_detection: Annotated[bool, Form()] = False, idempotency_key: UUID = Header(alias="Idempotency-Key"),
           teacher: User = Depends(teacher_only), db: Session = Depends(get_db), engine: EngineClient = Depends(get_engine)) -> dict:
    """The same Idempotency-Key returns the lecture it already made, so a retried upload is not stored twice."""
    same = db.scalar(select(Lecture).where(Lecture.owner_id == teacher.id, Lecture.idempotency_key == str(idempotency_key)))
    if same:
        return lecture_out(engine.lecture(same.id))
    if (model == "english") != (language == "en"):
        raise validation_error("/model", "english goes with language en; indic with hi, kn, te or ta")
    if engine_name and model != "indic":
        raise validation_error("/engine", "is only for model indic")
    form = {"language": language, "title": title, "speaker_detection": str(speaker_detection).lower()}
    if engine_name:
        form["engine"] = engine_name
    view = engine.upload_lecture(audio.file, audio.filename or "audio", audio.content_type, form)
    db.add(Lecture(id=view["id"], owner_id=teacher.id, idempotency_key=str(idempotency_key)))
    db.commit()
    return lecture_out(view)


@router.get("")
def list_lectures(teacher: User = Depends(teacher_only), db: Session = Depends(get_db),
                  engine: EngineClient = Depends(get_engine)) -> dict:
    return {"items": list_for(db, teacher, engine), "next_cursor": None}


@router.get("/{lecture_id}")
def get_lecture(lecture_id: str, teacher: User = Depends(teacher_only), db: Session = Depends(get_db),
                engine: EngineClient = Depends(get_engine)) -> dict:
    return lecture_out(engine.lecture(owned(db, lecture_id, teacher).id))


@router.delete("/{lecture_id}", status_code=204)
def delete_lecture(lecture_id: str, teacher: User = Depends(teacher_only), db: Session = Depends(get_db),
                   engine: EngineClient = Depends(get_engine)) -> HttpResponse:
    lecture = owned(db, lecture_id, teacher)
    try:
        engine.delete_lecture(lecture.id)
    except ProblemError as exc:
        if exc.status != 404:  # already gone from the engine: still forget it here
            raise
    db.delete(lecture)
    db.commit()
    return HttpResponse(status_code=204)


@router.get("/{lecture_id}/transcript")
def get_transcript(lecture_id: str, teacher: User = Depends(teacher_only), db: Session = Depends(get_db),
                   engine: EngineClient = Depends(get_engine)) -> dict:
    return engine.transcript(owned(db, lecture_id, teacher).id)


@router.put("/{lecture_id}/transcript")
def save_transcript(lecture_id: str, body: TranscriptEdit, teacher: User = Depends(teacher_only), db: Session = Depends(get_db),
                    engine: EngineClient = Depends(get_engine)) -> dict:
    return engine.save_transcript(owned(db, lecture_id, teacher).id, body.text)


@router.post("/{lecture_id}/process", response_model=JobOut, status_code=202, response_model_exclude_unset=True)
def process_lecture(lecture_id: str, body: ProcessRequest, request: Request, idempotency_key: UUID = Header(alias="Idempotency-Key"),
                    teacher: User = Depends(teacher_only), db: Session = Depends(get_db),
                    engine: EngineClient = Depends(get_engine)) -> JobOut:
    if len(set(body.formats)) != len(body.formats):
        raise validation_error("/formats", "must not repeat a format")
    job = process(db, teacher, owned(db, lecture_id, teacher), body.model_dump(), str(idempotency_key),
                  request.app.state.sessions, engine, request.app.state.ai, request.app.state.settings)
    return job_out(job)
