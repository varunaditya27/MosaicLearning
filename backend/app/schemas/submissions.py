from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.schemas.base import Request, Response
from app.schemas.classes import SLUG


class Source(Request):
    transcript_text: str = Field(min_length=1, max_length=200_000)
    grade: int = Field(ge=1, le=12)
    subject: str = Field(pattern=SLUG, max_length=120)
    output_language: Literal["en", "hi", "kn", "te", "ta"]


class SubmitMaterialsRequest(Request):
    job_id: str = Field(pattern=r"^[A-Za-z0-9_-]+$", max_length=64)
    source: Source


class JobOut(Response):
    id: str
    type: Literal["revision"]
    status: Literal["queued", "running", "completed", "failed"]
    stage: Literal["content"] | None
    error: dict | None
    created_at: str
    updated_at: str


class JobResultItem(Response):
    content_id: str
    version_id: str
    format: str


class JobResultOut(Response):
    kind: Literal["content"] = "content"
    items: list[JobResultItem]


class RejectRequest(Request):
    feedback: str = Field(min_length=1, max_length=2000)
