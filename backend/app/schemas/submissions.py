from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.schemas.base import Request, Response


class SubmitMaterialsRequest(Request):
    job_id: str = Field(pattern=r"^[A-Za-z0-9_-]+$", max_length=64)


class JobOut(Response):
    id: str
    type: Literal["generate", "lecture_materials", "revision", "answer"]
    status: Literal["queued", "running", "completed", "failed", "cancelled"]
    stage: Literal["curriculum", "teaching", "content", "review"] | None
    conversation_id: str | None = None
    lecture_id: str | None = None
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


class MessageResultOut(Response):
    kind: Literal["message"]
    conversation_id: str
    message_id: str


class RejectRequest(Request):
    feedback: str = Field(min_length=1, max_length=2000)
