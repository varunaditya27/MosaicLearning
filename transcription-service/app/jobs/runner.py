"""Runs jobs one at a time, in FIFO order, on a worker thread (CPU only: parallel jobs would contend)."""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any, Callable

from app.errors import JobCancelled, TranscriptionFailed
from app.jobs.store import Job, JobStore

log = logging.getLogger(__name__)

# pipeline(job, report(progress, message)) -> transcript dict. Runs in a thread.
PipelineFn = Callable[[Job, Callable[[int, str], None]], dict[str, Any]]


class QueueFull(Exception):
    pass


class Runner:
    def __init__(self, store: JobStore, pipeline: PipelineFn, max_queue: int) -> None:
        self._store = store
        self._pipeline = pipeline
        self._max_queue = max_queue
        self._queue: asyncio.Queue[str] = asyncio.Queue()
        self._task: asyncio.Task[None] | None = None

    def start(self) -> None:
        self._task = asyncio.create_task(self._worker(), name="transcription-worker")

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    def check_capacity(self) -> None:
        if self._queue.qsize() >= self._max_queue:
            raise QueueFull()

    def enqueue(self, job: Job) -> None:
        self._queue.put_nowait(job.job_id)

    async def _worker(self) -> None:
        while True:
            job_id = await self._queue.get()
            try:
                job = self._store.get(job_id)
                if job is None or not self._store.mark_processing(job):
                    continue  # Cancelled while queued.
                await self._run(job)
            finally:
                self._queue.task_done()

    async def _run(self, job: Job) -> None:
        started = time.monotonic()

        def report(progress: int, message: str) -> None:
            self._store.set_progress(job, progress, message)

        try:
            result = await asyncio.to_thread(self._pipeline, job, report)
        except JobCancelled:
            log.info("job %s cancelled", job.job_id)
            return
        except TranscriptionFailed as exc:
            log.info("job %s failed: transcription_failed", job.job_id)
            self._store.fail(job, exc.to_problem())
            return
        except Exception as exc:  # noqa: BLE001 - never let one job kill the worker
            log.exception("job %s crashed: %s", job.job_id, type(exc).__name__)
            self._store.fail(job, TranscriptionFailed("Unexpected error while transcribing.").to_problem())
            return
        if job.cancel.is_set():
            return
        self._store.complete(job, result)
        log.info("job %s completed in %.1fs", job.job_id, time.monotonic() - started)
