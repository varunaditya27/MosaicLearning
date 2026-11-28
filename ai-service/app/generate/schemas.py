"""Request bodies of /generate/* that this service implements (contracts/openapi/ai-service.yaml)."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

Slug = Annotated[str, Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$", max_length=120)]
Language = Literal["en", "hi", "kn", "te", "ta"]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")  # unknown request fields are a 400 (contracts/README.md)


class ChatMessage(Strict):
    role: Literal["user", "assistant"]
    content: Annotated[str, Field(min_length=1, max_length=4000)]


class AnswerRequest(Strict):
    question: Annotated[str, Field(min_length=1, max_length=2000)]
    grade: Annotated[int, Field(ge=1, le=12)]
    subject: Slug
    concept_id: Slug | None = None
    output_language: Language
    history: Annotated[list[ChatMessage], Field(max_length=6)] = []
    allow_ungrounded: bool = False


class Revision(Strict):
    previous_body: dict
    feedback: Annotated[str, Field(min_length=1, max_length=2000)]


class ConceptGenerateRequest(Strict):
    concept_id: Slug
    grade: Annotated[int, Field(ge=1, le=12)]
    subject: Slug
    output_language: Language
    revision: Revision | None = None


class QuizGenerateRequest(ConceptGenerateRequest):
    question_count: Annotated[int, Field(ge=1, le=20)] = 5
