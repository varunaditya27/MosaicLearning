from __future__ import annotations

import asyncio
import logging
import os
import re
import shutil
import uuid
from pathlib import Path
from datetime import datetime, timedelta, timezone

from app.config import Settings
from app.errors import AppError
from app.generate.pipeline import generate_all, material
from app.llm.base import LLMClient
from app.render.slides_pdf import render_slides_pdf
from app.render.tts import Narrator
from app.render.video import render_video
from app.schemas import TEXT_FORMATS, VIDEO_FORMATS, JobRequest

log = logging.getLogger(__name__)
MAX_ACTIVE_JOBS = 20
FINISHED = {"completed", "failed", "cancelled"}


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Job:
    def __init__(self, request: JobRequest) -> None:
        self.id = uuid.uuid4().hex
        self.request = request
        self.status = "queued"
        self.stage = "queued"
        self.created_at = self.updated_at = _now()
        self.result: dict | None = None
        self.error: dict | None = None
        self.task: asyncio.Task | None = None

    def set(self, *, status: str | None = None, stage: str | None = None) -> None:
        self.status = status or self.status
        self.stage = stage or self.stage
        self.updated_at = _now()

    def view(self) -> dict:
        out = {"job_id": self.id, "status": self.status, "stage": self.stage,
               "created_at": self.created_at.isoformat(), "updated_at": self.updated_at.isoformat(),
               "formats": list(self.request.formats)}
        if self.result is not None:
            out["result"] = self.result
        if self.error is not None:
            out["error"] = self.error
        return out


class JobManager:
    """In-memory jobs (this service keeps no database). Restarting the service forgets all jobs."""

    def __init__(self, settings: Settings, llm: LLMClient, narrator: Narrator) -> None:
        self.settings, self.llm, self.narrator = settings, llm, narrator
        self.jobs: dict[str, Job] = {}
        self.root = settings.data_dir / "jobs"
        self._slots = asyncio.Semaphore(settings.max_concurrent_jobs)
        self._janitor: asyncio.Task | None = None

    async def start(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)  # leftovers from a previous run belong to forgotten jobs
        self.root.mkdir(parents=True, exist_ok=True)
        if not self.exports_writable():
            log.warning("the export folder is not writable; finished videos will not be saved there")
        self._janitor = asyncio.create_task(self._sweep_forever())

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

    def get(self, job_id: str) -> Job:
        job = self.jobs.get(job_id)
        if job is None:
            raise AppError(404, "not_found", "Job not found", "Unknown or expired job id.")
        return job

    def submit(self, request: JobRequest) -> Job:
        if len(request.transcript_text) > self.settings.max_transcript_chars:
            raise AppError(413, "payload_too_large", "Transcript too long",
                           f"At most {self.settings.max_transcript_chars} characters are accepted.")
        if sum(1 for j in self.jobs.values() if j.status not in FINISHED) >= MAX_ACTIVE_JOBS:
            raise AppError(429, "rate_limited", "Too many jobs in progress", retryable=True,
                           retry_after_seconds=60)
        if "narrated_video" in request.formats and self.narrator.missing_files():
            raise AppError(503, "upstream_unavailable", "Kokoro model files are missing",
                           "Download kokoro-v1.0.onnx and voices-v1.0.bin into models/ (see README).")
        job = Job(request)
        self.jobs[job.id] = job
        job.task = asyncio.create_task(self._run(job))
        return job

    def cancel_or_discard(self, job_id: str) -> None:
        job = self.get(job_id)
        if job.status in FINISHED:
            self._discard(job)
            return
        if job.task:
            job.task.cancel()
        # Mark it here as well: a task cancelled before it first runs never reaches its own handler.
        self._mark_cancelled(job)

    def _mark_cancelled(self, job: Job) -> None:
        job.set(status="cancelled", stage="cancelled")
        job.error = {"type": "about:blank", "title": "Job cancelled", "status": 409,
                     "code": "job_cancelled", "retryable": False}
        shutil.rmtree(self.root / job.id, ignore_errors=True)

    def _discard(self, job: Job) -> None:
        self.jobs.pop(job.id, None)
        shutil.rmtree(self.root / job.id, ignore_errors=True)

    async def _run(self, job: Job) -> None:
        req = job.request
        try:
            async with self._slots:
                async def stage(name: str) -> None:
                    job.set(status="running", stage=name)

                await stage("starting")
                text_formats = [f for f in req.formats if f in TEXT_FORMATS]
                want_video = any(f in VIDEO_FORMATS for f in req.formats)
                texts, plan = await generate_all(
                    self.llm, self.settings, transcript=req.transcript_text, grade=req.grade,
                    subject=req.subject, language=req.output_language, text_formats=text_formats,
                    want_plan=want_video, on_stage=stage)
                files: dict[str, Path] = {}
                if "slides" in texts:
                    await stage("typesetting")
                    pdf = self.root / job.id / "slides.pdf"
                    try:
                        await asyncio.to_thread(render_slides_pdf, texts["slides"]["body"], req.grade, req.subject, pdf)
                        texts["slides"]["body"]["pdf_url"] = f"/api/v1/jobs/{job.id}/files/slides.pdf"
                        files["slides"] = pdf
                    except Exception as exc:  # the slides are still delivered, just without a PDF
                        log.warning("job %s: the slides PDF could not be made: %s", job.id, type(exc).__name__)
                video = None
                if plan is not None:
                    narrator = self.narrator if "narrated_video" in req.formats else None
                    video = await render_video(plan[0], narrator, self.root / job.id, self.settings, stage)
                    files.update({k: video[k] for k in ("animation", "narrated_video", "poster") if k in video})
                if files:
                    await self._export(job, files)

                materials = []
                for fmt in req.formats:
                    if fmt in TEXT_FORMATS:
                        materials.append(texts[fmt])
                    else:
                        body = {"title": plan[0].title, "scenes": video["scenes"],
                                "duration_seconds": video["duration_seconds"],
                                "video_url": f"/api/v1/jobs/{job.id}/files/{fmt}.mp4",
                                "poster_url": f"/api/v1/jobs/{job.id}/files/poster.jpg"}
                        materials.append(material(fmt, req.output_language, body, plan[1]))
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

    async def _export(self, job: Job, files: dict[str, Path]) -> None:
        """Keep a copy of the finished files outside the job's lifetime. A failure here never fails the job."""
        stem = f"class-{job.request.grade}-{job.request.subject}"

        def copy() -> None:
            taken = [int(m.group(1)) for p in self.settings.export_dir.glob(f"{stem}-*")
                     if (m := re.fullmatch(rf"{re.escape(stem)}-(\d+)", p.name))]
            number = max(taken, default=0) + 1
            while True:  # creating the folder claims the number, so two jobs finishing together cannot share one
                folder = self.settings.export_dir / f"{stem}-{number}"
                try:
                    folder.mkdir()
                    break
                except FileExistsError:
                    number += 1
            for path in files.values():
                shutil.copy2(path, folder / path.name)

        try:
            await asyncio.to_thread(copy)
            log.info("job %s: files saved to the export folder", job.id)
        except OSError as exc:
            log.warning("job %s: could not save files to the export folder: %s", job.id, exc)

    async def _sweep_forever(self) -> None:
        while True:
            await asyncio.sleep(600)
            cutoff = _now() - timedelta(hours=self.settings.job_ttl_hours)
            for job in [j for j in self.jobs.values() if j.status in FINISHED and j.updated_at < cutoff]:
                self._discard(job)
