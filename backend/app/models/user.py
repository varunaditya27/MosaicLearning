from __future__ import annotations

from datetime import datetime

from sqlalchemy import Integer, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, created_at


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str] = mapped_column(String(80))
    role: Mapped[str] = mapped_column(String(10))  # "student" or "teacher"; self-selected and unverified
    # The student's learning context (GET/PUT /context): what self-study and chat default to.
    learning_grade: Mapped[int | None] = mapped_column(SmallInteger)
    learning_subject: Mapped[str | None] = mapped_column(String(120))
    learning_language: Mapped[str | None] = mapped_column(String(2))
    # Every session and refresh token carries this number; signing out raises it, so all earlier tokens stop working.
    session_epoch: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    created_at: Mapped[datetime] = created_at()
