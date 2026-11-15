from __future__ import annotations

from datetime import datetime

from sqlalchemy import ForeignKey, Index, Integer, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created_at


class QuizAttempt(Base):
    """One try at a quiz by one student. Every try is kept. The score is worked out by the server, not sent by the browser."""

    __tablename__ = "quiz_attempts"
    __table_args__ = (Index("ix_quiz_attempts_content_class", "content_id", "class_id"),)

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    student_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    content_id: Mapped[str] = mapped_column(ForeignKey("contents.id", ondelete="CASCADE"))
    version_id: Mapped[str] = mapped_column(ForeignKey("content_versions.id", ondelete="CASCADE"))
    class_id: Mapped[str] = mapped_column(ForeignKey("classes.id", ondelete="CASCADE"))  # the class it was shared through
    score: Mapped[int] = mapped_column(Integer)
    total: Mapped[int] = mapped_column(Integer)  # scored questions: multiple choice and true or false
    answers: Mapped[list] = mapped_column(JSONB)  # [{question_index, pick, typed, correct}]
    created_at: Mapped[datetime] = created_at()
