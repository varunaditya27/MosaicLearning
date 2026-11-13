"""In-memory lecture state. Lost on restart, on purpose: this is a demo, not the Backend."""

from __future__ import annotations

import asyncio
import secrets
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

LectureStatus = Literal["transcribing", "transcribed", "generating", "ready", "failed"]
GenerationStatus = Literal["queued", "running", "completed", "failed", "cancelled"]


def _now() -> datetime:
    return datetime.now(timezone.utc)


def new_lecture_id() -> str:
    return "lec_" + secrets.token_hex(10)


@dataclass
class Generation:
    request: dict[str, Any]
    job_id: str | None = None
    status: GenerationStatus = "queued"
    stage: str | None = None
    materials: list[dict[str, Any]] | None = None
    error: dict[str, Any] | None = None
    started_at: datetime = field(default_factory=_now)
    finished_at: datetime | None = None

    def view(self) -> dict[str, Any]:
        return {"job_id": self.job_id, "status": self.status, "stage": self.stage,
                "formats": list(self.request["formats"]), "grade": self.request["grade"],
                "subject": self.request["subject"], "output_language": self.request["output_language"],
                "error": self.error, "started_at": self.started_at.isoformat(),
                "finished_at": self.finished_at.isoformat() if self.finished_at else None}


@dataclass
class Lecture:
    id: str
    title: str
    model: str
    language: str
    engine: str | None
    audio_file: Path
    audio_contract_path: str
    created_at: datetime = field(default_factory=_now)
    transcription_status: Literal["submitting", "queued", "processing", "completed", "failed"] = "submitting"
    progress: int = 0
    message: str | None = None
    transcription_job_id: str | None = None
    transcript: dict[str, Any] | None = None
    edited_text: str | None = None
    edited_at: datetime | None = None
    error: dict[str, Any] | None = None
    generation: Generation | None = None

    @property
    def status(self) -> LectureStatus:
        if self.transcription_status == "failed" and self.edited_text is None:
            return "failed"
        if self.transcript is None and self.edited_text is None:
            return "transcribing"
        if self.generation is not None:
            if self.generation.status in ("queued", "running"):
                return "generating"
            if self.generation.status == "completed":
                return "ready"
        return "transcribed"

    @property
    def effective_text(self) -> str | None:
        if self.edited_text is not None:
            return self.edited_text
        if self.transcript is not None:
            return self.transcript["transcription"]["full_text"]
        return None

    def view(self) -> dict[str, Any]:
        meta = (self.transcript or {}).get("metadata") or {}
        return {
            "id": self.id,
            "title": self.title,
            "status": self.status,
            "transcription_status": self.transcription_status,
            "progress": self.progress,
            "message": self.message,
            "model": self.model,
            "language": self.language,
            "engine": self.engine or meta.get("engine"),
            "duration_seconds": meta.get("duration_seconds"),
            "quality_flag": meta.get("quality_flag"),
            "overall_confidence": meta.get("overall_confidence"),
            "transcript_edited": self.edited_text is not None,
            "error": self.error,
            "generation": self.generation.view() if self.generation else None,
            "created_at": self.created_at.isoformat(),
        }


class Store:
    def __init__(self) -> None:
        self.lectures: dict[str, Lecture] = {}
        self.tasks: dict[str, set[asyncio.Task[Any]]] = {}

    def add(self, lecture: Lecture) -> None:
        self.lectures[lecture.id] = lecture

    def get(self, lecture_id: str) -> Lecture | None:
        return self.lectures.get(lecture_id)

    def all(self) -> list[Lecture]:
        return sorted(self.lectures.values(), key=lambda l: l.created_at, reverse=True)

    def track(self, lecture_id: str, task: asyncio.Task[Any]) -> None:
        bucket = self.tasks.setdefault(lecture_id, set())
        bucket.add(task)
        task.add_done_callback(bucket.discard)

    def cancel_tasks(self, lecture_id: str) -> None:
        for task in list(self.tasks.pop(lecture_id, set())):
            task.cancel()

    def remove(self, lecture_id: str) -> Lecture | None:
        self.cancel_tasks(lecture_id)
        return self.lectures.pop(lecture_id, None)
