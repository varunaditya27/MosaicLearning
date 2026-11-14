from __future__ import annotations

from datetime import datetime
from typing import Annotated, Any, Literal

from pydantic import Field, StringConstraints, field_validator

from app.schemas.base import Format, Request, Response, ReviewStatus
from app.schemas.classes import CLASS_ID


class ContentOut(Response):
    id: str
    origin: Literal["self_generated", "lecture_derived"]
    format: Format
    title: str
    owner_id: str
    lecture_id: str | None = None
    latest_version_number: int
    created_at: datetime


class ContentVersionOut(Response):
    id: str
    content_id: str
    version_number: int
    source: Literal["generated", "revised"]
    revision_feedback: str | None = None
    status: Literal["generated", "approved"]
    material: dict[str, Any]
    created_at: datetime


class ContentDetailOut(Response):
    content: ContentOut
    version: ContentVersionOut


class ReviewOut(Response):
    id: str
    status: ReviewStatus
    content_id: str
    version_id: str
    lecture_id: str | None = None
    format: Format
    title: str
    ai_review_passed: bool
    feedback: str | None = None
    created_at: datetime


class ReviewList(Response):
    items: list[ReviewOut]


class ReviewDetailOut(Response):
    review: ReviewOut
    version: ContentVersionOut
    published_class_ids: list[str]


class ClassIdsRequest(Request):
    class_ids: list[Annotated[str, StringConstraints(pattern=CLASS_ID, max_length=40)]] = Field(min_length=1)

    @field_validator("class_ids")
    @classmethod
    def _unique(cls, value: list[str]) -> list[str]:
        if len(set(value)) != len(value):
            raise ValueError("must not repeat a class")
        return value
