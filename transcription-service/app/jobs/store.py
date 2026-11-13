"""Job state: in memory, with one JSON snapshot per job on container-local disk. No database.

- At most one active (queued or processing) job per lecture_id.
- Results are kept `result_ttl_hours` after completion, then removed.
- On startup, jobs that were active when the process stopped are marked failed and retryable.
"""

from __future__ import annotations

import json
import logging
import os
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ulid import ULID

from app.errors import TranscriptionFailed

log = logging.getLogger(__name__)

ACTIVE = ("queued", "processing")
TERMINAL = ("completed", "failed", "cancelled")


@dataclass
class Job:
    job_id: str
    lecture_id: str
    request: dict[str, Any]
    status: str = "queued"
    progress: int = 0
    message: str | None = None
    error: dict[str, Any] | None = None
    result: dict[str, Any] | None = None
    created_at: float = field(default_factory=time.time)
    finished_at: float | None = None
    cancel: threading.Event = field(default_factory=threading.Event, repr=False)

    def snapshot(self) -> dict[str, Any]:
        return {k: v for k, v in self.__dict__.items() if k != "cancel"}

    def status_body(self) -> dict[str, Any]:
        body: dict[str, Any] = {
            "job_id": self.job_id,
            "lecture_id": self.lecture_id,
            "status": self.status,
            "progress": self.progress,
        }
        if self.message and self.status in ACTIVE:
            body["message"] = self.message
        if self.status == "failed" and self.error:
            body["error"] = self.error
        return body


class ActiveJobExists(Exception):
    pass


class JobStore:
    def __init__(self, job_dir: Path, ttl_hours: int) -> None:
        self._dir = job_dir
        self._ttl = ttl_hours * 3600
        self._jobs: dict[str, Job] = {}
        self._lock = threading.RLock()

    # --- persistence -------------------------------------------------------------------------
    def _path(self, job_id: str) -> Path:
        return self._dir / f"{job_id}.json"

    def _persist(self, job: Job) -> None:
        tmp = self._path(job.job_id).with_suffix(".tmp")
        tmp.write_text(json.dumps(job.snapshot()))
        os.replace(tmp, self._path(job.job_id))

    def load(self) -> None:
        """Reload snapshots; jobs interrupted by a restart become failed with retryable true."""
        self._dir.mkdir(parents=True, exist_ok=True)
        for path in self._dir.glob("*.json"):
            try:
                data = json.loads(path.read_text())
                job = Job(**data)
            except (ValueError, TypeError):
                log.warning("dropping unreadable job snapshot %s", path.name)
                path.unlink(missing_ok=True)
                continue
            if job.status in ACTIVE:
                err = TranscriptionFailed("The service restarted while this job was running.", retryable=True)
                job.status, job.error, job.finished_at = "failed", err.to_problem(), time.time()
                self._persist(job)
            self._jobs[job.job_id] = job
        self.sweep()

    # --- operations --------------------------------------------------------------------------
    def create(self, lecture_id: str, request: dict[str, Any]) -> Job:
        with self._lock:
            if self.active_for(lecture_id) is not None:
                raise ActiveJobExists(lecture_id)
            job = Job(job_id=f"transcribe_job_{ULID()}", lecture_id=lecture_id, request=request)
            self._jobs[job.job_id] = job
            self._persist(job)
            return job

    def active_for(self, lecture_id: str) -> Job | None:
        with self._lock:
            return next((j for j in self._jobs.values() if j.lecture_id == lecture_id and j.status in ACTIVE), None)

    def get(self, job_id: str) -> Job | None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is not None and self._expired(job):
                self._remove(job_id)
                return None
            return job

    def set_progress(self, job: Job, progress: int, message: str | None) -> None:
        # Progress is kept in memory only; snapshots are written on status changes.
        with self._lock:
            if job.status == "processing":
                job.progress = max(job.progress, min(progress, 99))
                job.message = message

    def mark_processing(self, job: Job) -> bool:
        with self._lock:
            if job.status != "queued" or job.job_id not in self._jobs:
                return False
            job.status, job.message = "processing", "Starting"
            self._persist(job)
            return True

    def complete(self, job: Job, result: dict[str, Any]) -> None:
        with self._lock:
            if job.job_id not in self._jobs:
                return  # Cancelled while finishing.
            job.status, job.progress, job.message = "completed", 100, None
            job.result, job.finished_at = result, time.time()
            self._persist(job)

    def fail(self, job: Job, error: dict[str, Any]) -> None:
        with self._lock:
            if job.job_id not in self._jobs:
                return
            job.status, job.error, job.message, job.finished_at = "failed", error, None, time.time()
            self._persist(job)

    def cancel_or_discard(self, job_id: str) -> bool:
        """DELETE semantics: stop an active job (cancelled, then removed) or discard a finished one."""
        with self._lock:
            job = self.get(job_id)
            if job is None:
                return False
            if job.status in ACTIVE:
                job.cancel.set()
                job.status = "cancelled"
            self._remove(job_id)
            return True

    def sweep(self) -> int:
        with self._lock:
            expired = [j.job_id for j in self._jobs.values() if self._expired(j)]
            for job_id in expired:
                self._remove(job_id)
            return len(expired)

    # --- helpers -----------------------------------------------------------------------------
    def _expired(self, job: Job) -> bool:
        return job.status in TERMINAL and job.finished_at is not None and time.time() - job.finished_at > self._ttl

    def _remove(self, job_id: str) -> None:
        self._jobs.pop(job_id, None)
        self._path(job_id).unlink(missing_ok=True)
