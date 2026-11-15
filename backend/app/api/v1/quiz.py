from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import student_only, teacher_only
from app.models import User
from app.schemas.base import Page
from app.schemas.quiz import QuizAttemptIn, QuizAttemptOut, TeacherQuizAttemptOut
from app.services import quiz

router = APIRouter(tags=["quiz"])
EXCLUDE = {"response_model_exclude_unset": True}


@router.post("/content/{content_id}/quiz-attempts", response_model=QuizAttemptOut, status_code=201, **EXCLUDE)
def save_attempt(content_id: str, body: QuizAttemptIn, student: User = Depends(student_only), db: Session = Depends(get_db)):
    return quiz.record(db, student, content_id, body)


@router.get("/content/{content_id}/quiz-attempts", response_model=Page[QuizAttemptOut], **EXCLUDE)
def my_attempts(content_id: str, cursor: str | None = None, limit: int = Query(20, ge=1, le=100),
                student: User = Depends(student_only), db: Session = Depends(get_db)) -> dict:
    return quiz.mine(db, student, content_id, cursor, limit)


@router.get("/teacher/materials/{content_id}/quiz-attempts", response_model=Page[TeacherQuizAttemptOut], **EXCLUDE)
def class_attempts(content_id: str, cursor: str | None = None, limit: int = Query(20, ge=1, le=100),
                   teacher: User = Depends(teacher_only), db: Session = Depends(get_db)) -> dict:
    return quiz.of_my_classes(db, teacher, content_id, cursor, limit)
