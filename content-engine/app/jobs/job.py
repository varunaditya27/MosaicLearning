"""One job's state, as the API shows it."""
from __future__ import annotations

import asyncio
import uuid
from collections.abc import Callable
from datetime import datetime, timezone

from app.api.schemas import JobRequest

FINISHED = {"completed", "failed", "cancelled"}


def now() -> datetime:
    return datetime.now(timezone.utc)


class Job:
    def __init__(self, request: JobRequest, owner: str) -> None:
        self.id = uuid.uuid4().hex
        self.request = request
        self.owner = owner
        self.status = "queued"
        self.stage = "queued"
        self.created_at = self.updated_at = now()
        self.result: dict | None = None
        self.error: dict | None = None
        self.task: asyncio.Task | None = None
        self.on_change: Callable[[Job], None] | None = None

    def set(self, *, status: str | None = None, stage: str | None = None) -> None:
        self.status = status or self.status
        self.stage = stage or self.stage
        self.updated_at = now()
        if self.on_change:
            self.on_change(self)

    def record(self) -> dict:
        """Everything needed to bring the job back after a restart."""
        return {"id": self.id, "owner": self.owner, "request": self.request.model_dump(mode="json"), "status": self.status,
                "stage": self.stage, "created_at": self.created_at.isoformat(), "updated_at": self.updated_at.isoformat(),
                "result": self.result, "error": self.error}

    @classmethod
    def restore(cls, record: dict) -> Job:
        job = cls(JobRequest.model_validate(record["request"]), record["owner"])
        job.id, job.status, job.stage = record["id"], record["status"], record["stage"]
        job.created_at, job.updated_at = datetime.fromisoformat(record["created_at"]), datetime.fromisoformat(record["updated_at"])
        job.result, job.error = record["result"], record["error"]
        return job

    def view(self) -> dict:
        out = {"job_id": self.id, "status": self.status, "stage": self.stage,
               "created_at": self.created_at.isoformat(), "updated_at": self.updated_at.isoformat(),
               "formats": list(self.request.formats),
               "request": self.request.model_dump(include={"transcript_text", "grade", "subject", "output_language"})}
        if self.result is not None:
            out["result"] = self.result
        if self.error is not None:
            out["error"] = self.error
        return out
