from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.schemas.base import Request, Response


class SubmitMaterialsRequest(Request):
    job_id: str = Field(pattern=r"^[A-Za-z0-9_-]+$", max_length=64)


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
