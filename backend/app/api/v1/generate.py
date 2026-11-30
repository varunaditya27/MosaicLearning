"""/generate/*: study material about one curriculum concept, made by the AI service in a job."""

from __future__ import annotations

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Header, Request
from pydantic import Field
from sqlalchemy.orm import Session

from app.clients.ai import AiClient
from app.db import get_db
from app.deps import current_user, get_ai
from app.models import User
from app.schemas.base import Request as Body
from app.schemas.classes import SLUG
from app.schemas.submissions import JobOut
from app.services.generation import start
from app.services.revisions import job_out

router = APIRouter(prefix="/generate", tags=["generate"])
EXCLUDE = {"response_model_exclude_unset": True}


class GenerateRequest(Body):
    concept_id: str = Field(pattern=SLUG, max_length=120)
    grade: int = Field(ge=1, le=12)
    subject: str = Field(pattern=SLUG, max_length=120)
    output_language: Literal["en", "hi", "kn", "te", "ta"]


class GenerateQuizRequest(GenerateRequest):
    question_count: int = Field(5, ge=1, le=20)


def _start(fmt: str, body: GenerateRequest, request: Request, key: UUID, user: User, db: Session, ai: AiClient) -> JobOut:
    state = request.app.state
    return job_out(start(db, user, fmt, body.model_dump(), str(key), state.sessions, ai, state.engine, state.settings))


@router.post("/explanation", response_model=JobOut, status_code=202, **EXCLUDE)
def generate_explanation(body: GenerateRequest, request: Request, idempotency_key: UUID = Header(alias="Idempotency-Key"),
                         user: User = Depends(current_user), db: Session = Depends(get_db), ai: AiClient = Depends(get_ai)) -> JobOut:
    return _start("explanation", body, request, idempotency_key, user, db, ai)


@router.post("/notes", response_model=JobOut, status_code=202, **EXCLUDE)
def generate_notes(body: GenerateRequest, request: Request, idempotency_key: UUID = Header(alias="Idempotency-Key"),
                   user: User = Depends(current_user), db: Session = Depends(get_db), ai: AiClient = Depends(get_ai)) -> JobOut:
    return _start("notes", body, request, idempotency_key, user, db, ai)


@router.post("/slides", response_model=JobOut, status_code=202, **EXCLUDE)
def generate_slides(body: GenerateRequest, request: Request, idempotency_key: UUID = Header(alias="Idempotency-Key"),
                    user: User = Depends(current_user), db: Session = Depends(get_db), ai: AiClient = Depends(get_ai)) -> JobOut:
    return _start("slides", body, request, idempotency_key, user, db, ai)


@router.post("/quiz", response_model=JobOut, status_code=202, **EXCLUDE)
def generate_quiz(body: GenerateQuizRequest, request: Request, idempotency_key: UUID = Header(alias="Idempotency-Key"),
                  user: User = Depends(current_user), db: Session = Depends(get_db), ai: AiClient = Depends(get_ai)) -> JobOut:
    return _start("quiz", body, request, idempotency_key, user, db, ai)
