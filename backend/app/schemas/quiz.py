from __future__ import annotations

from datetime import datetime

from pydantic import Field

from app.schemas.base import Request, Response


class AnswerIn(Request):
    question_index: int = Field(ge=0, le=99)
    pick: int | None = Field(default=None, ge=0, le=5)  # an option index; true or false is 1 or 0
    typed: str | None = Field(default=None, max_length=1000)


class QuizAttemptIn(Request):
    answers: list[AnswerIn] = Field(min_length=1, max_length=100)


class AnswerOut(Response):
    question_index: int
    pick: int | None
    typed: str | None
    correct: bool | None  # null for a typed answer, which is not scored


class QuizAttemptOut(Response):
    id: str
    content_id: str
    version_id: str
    score: int
    total: int
    answers: list[AnswerOut]
    created_at: datetime


class StudentRef(Response):
    id: str
    display_name: str


class TeacherQuizAttemptOut(QuizAttemptOut):
    class_id: str
    student: StudentRef
