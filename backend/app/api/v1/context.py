from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import student_only
from app.errors import ProblemError
from app.models import User
from app.schemas.conversations import LearningContext

router = APIRouter(tags=["context"])


@router.get("/context", response_model=LearningContext)
def get_context(student: User = Depends(student_only)) -> LearningContext:
    if student.learning_grade is None:
        raise ProblemError(404, "not_found", "No learning context set yet.")
    return LearningContext(grade=student.learning_grade, subject=student.learning_subject, language=student.learning_language)


@router.put("/context", response_model=LearningContext)
def set_context(body: LearningContext, student: User = Depends(student_only), db: Session = Depends(get_db)) -> LearningContext:
    student.learning_grade, student.learning_subject, student.learning_language = body.grade, body.subject, body.language
    db.commit()
    return body
