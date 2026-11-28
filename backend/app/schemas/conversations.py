from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import Field

from app.schemas.base import Request, Response
from app.schemas.classes import CLASS_ID, SLUG

Language = Literal["en", "hi", "kn", "te", "ta"]
Visibility = Literal["class", "private"]


class LearningContext(Request):
    grade: int = Field(ge=1, le=12)
    subject: str = Field(pattern=SLUG, max_length=120)
    language: Language


class CreateConversationRequest(Request):
    grade: int = Field(ge=1, le=12)
    subject: str = Field(pattern=SLUG, max_length=120)
    class_id: str | None = Field(None, pattern=CLASS_ID, max_length=40)
    visibility: Visibility | None = None
    concept_id: str | None = Field(None, pattern=SLUG, max_length=120)
    title: str | None = Field(None, max_length=120)


class UpdateConversationRequest(Request):
    visibility: Visibility


class PostMessageRequest(Request):
    text: str = Field(min_length=1, max_length=2000)
    output_language: Language
    allow_ungrounded: bool = False


class ConversationOut(Response):
    id: str
    title: str
    visibility: Visibility
    class_id: str | None = None
    grade: int
    subject: str
    concept_id: str | None = None
    message_count: int
    created_at: datetime
    updated_at: datetime


class TeacherConversationOut(Response):
    id: str
    student_name: str
    title: str
    concept_id: str | None = None
    message_count: int
    updated_at: datetime


class MessageOut(Response):
    id: str
    role: Literal["user", "assistant"]
    text: str | None = None
    material: dict[str, Any] | None = None
    created_at: datetime
