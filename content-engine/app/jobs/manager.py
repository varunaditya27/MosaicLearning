"""The job table: submit, look up, cancel, expire. Each job is also written to its folder, so a restart keeps finished
jobs and fails the ones it interrupted."""
from __future__ import annotations

import asyncio
import json
import logging
import os
import shutil
from datetime import timedelta

import httpx

from app.api.schemas import JobRequest
from app.config import Settings
from app.errors import AppError
from app.jobs.job import FINISHED, Job, now
from app.jobs.pipeline import produce
from app.llm.base import LLMClient
from app.render.video.tts import Narrator, RemoteNarrator

log = logging.getLogger(__name__)
MAX_ACTIVE_JOBS = 20


class JobManager:
    """Jobs live in memory and in `<job_dir>/<id>/job.json` (this service keeps no database). After a restart,
    finished jobs are still there and jobs that were queued or running are failed as retryable."""

    def __init__(self, settings: Settings, llm: LLMClient, narrator: Narrator, speech: httpx.AsyncClient | None = None) -> None:
        self.settings, self.llm, self.narrator, self.speech = settings, llm, narrator, speech
        self.jobs: dict[str, Job] = {}
        self.root = settings.job_dir or settings.data_dir / "jobs"
        self._slots = asyncio.Semaphore(settings.max_concurrent_jobs)
        self._janitor: asyncio.Task | None = None

    async def start(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        self._load()
        if not self.exports_writable():
            log.warning("the export folder is not writable; finished videos will not be saved there")
        self._janitor = asyncio.create_task(self._sweep_forever())

    def _load(self) -> None:
        for folder in [f for f in self.root.iterdir() if f.is_dir()]:
            try:
                job = Job.restore(json.loads((folder / "job.json").read_text(encoding="utf-8")))
                if job.id != folder.name:
                    raise ValueError("folder and id differ")
            except (OSError, ValueError, KeyError, TypeError):
                log.warning("dropped an unreadable job folder")  # no job data in the log
                shutil.rmtree(folder, ignore_errors=True)
                continue
            job.on_change = self._save
            if job.status not in FINISHED:
                job.error = AppError(500, "internal_error", "Interrupted by a restart",
                                     "The content engine restarted while this was running.", retryable=True).problem()
                job.set(status="failed", stage="failed")
            self.jobs[job.id] = job

    def _save(self, job: Job) -> None:
        folder = self.root / job.id
        try:
            folder.mkdir(parents=True, exist_ok=True, mode=0o700)
            temp = folder / "job.json.tmp"
            fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as out:
                json.dump(job.record(), out, ensure_ascii=False)
            os.replace(temp, folder / "job.json")
        except OSError:
            log.warning("could not save job %s", job.id)  # the job still runs; only a restart would lose it

    def exports_writable(self) -> bool:
        try:
            self.settings.export_dir.mkdir(parents=True, exist_ok=True)
        except OSError:
            return False
        return os.access(self.settings.export_dir, os.W_OK)

    async def stop(self) -> None:
        tasks = [j.task for j in self.jobs.values() if j.task and not j.task.done()]
        if self._janitor:
            tasks.append(self._janitor)
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    def _find(self, job_id: str) -> Job:
        job = self.jobs.get(job_id)
        if job is None:
            raise AppError(404, "not_found", "Job not found", "Unknown or expired job id.")
        return job

    def get(self, job_id: str, owner: str) -> Job:
        """Someone else's job is reported exactly like a missing one, so ids cannot be probed."""
        job = self._find(job_id)
        if job.owner != owner:
            raise AppError(404, "not_found", "Job not found", "Unknown or expired job id.")
        return job

    def submit(self, request: JobRequest, owner: str) -> Job:
        if len(request.transcript_text) > self.settings.max_transcript_chars:
            raise AppError(413, "payload_too_large", "Transcript too long",
                           f"At most {self.settings.max_transcript_chars} characters are accepted.")
        if sum(1 for j in self.jobs.values() if j.status not in FINISHED) >= MAX_ACTIVE_JOBS:
            raise AppError(429, "rate_limited", "Too many jobs in progress", retryable=True, retry_after_seconds=60)
        if "narrated_video" in request.formats:
            if request.output_language != "en" and self.speech is None:
                raise AppError(503, "upstream_unavailable", "Narration in this language is not set up",
                               "Set SPEECH_SERVICE_URL to the speech service (see README).")
            if request.output_language == "en" and self.narrator.missing_files():
                raise AppError(503, "upstream_unavailable", "Kokoro model files are missing",
                               "Download kokoro-v1.0.onnx and voices-v1.0.bin into models/ (see README).")
        job = Job(request, owner)
        job.on_change = self._save
        self.jobs[job.id] = job
        self._save(job)
        job.task = asyncio.create_task(self._run(job))
        return job

    def _narrator_for(self, job: Job) -> Narrator | RemoteNarrator:
        """Kokoro speaks English; the speech service speaks the other four languages."""
        language = job.request.output_language
        if language == "en" or self.speech is None or "narrated_video" not in job.request.formats:
            return self.narrator
        return RemoteNarrator(self.speech, language)

    def cancel_or_discard(self, job_id: str) -> None:
        job = self._find(job_id)
        if job.status in FINISHED:
            self._discard(job)
            return
        if job.task:
            job.task.cancel()
        # Mark it here as well: a task cancelled before it first runs never reaches its own handler.
        self._mark_cancelled(job)

    def _mark_cancelled(self, job: Job) -> None:
        job.error = {"type": "about:blank", "title": "Job cancelled", "status": 409, "code": "job_cancelled", "retryable": False}
        job.set(status="cancelled", stage="cancelled")
        shutil.rmtree(self.root / job.id, ignore_errors=True)

    def _discard(self, job: Job) -> None:
        self.jobs.pop(job.id, None)
        shutil.rmtree(self.root / job.id, ignore_errors=True)

    async def _run(self, job: Job) -> None:
        try:
            async with self._slots:
                async def stage(name: str) -> None:
                    job.set(status="running", stage=name)

                await stage("starting")
                materials = await produce(job, settings=self.settings, llm=self.llm, narrator=self._narrator_for(job),
                                          folder=self.root / job.id, stage=stage)
                job.result = {"materials": materials}
                job.set(status="completed", stage="done")
        except asyncio.CancelledError:
            self._mark_cancelled(job)
        except AppError as exc:
            job.error = exc.problem()
            job.set(status="failed", stage="failed")
        except Exception as exc:
            log.error("job %s crashed: %s", job.id, type(exc).__name__, exc_info=True)  # never log request data
            job.error = AppError(500, "internal_error", "Unexpected error", retryable=False).problem()
            job.set(status="failed", stage="failed")

    async def _sweep_forever(self) -> None:
        while True:
            await asyncio.sleep(600)
            cutoff = now() - timedelta(hours=self.settings.job_ttl_hours)
            for job in [j for j in self.jobs.values() if j.status in FINISHED and j.updated_at < cutoff]:
                self._discard(job)
