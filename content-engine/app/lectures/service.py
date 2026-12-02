from __future__ import annotations

import asyncio
import copy
import logging
import shutil
from typing import Any

import httpx

from app.errors import AppError
from app.api.routes import _FILES
from app.jobs.job import Job
from app.jobs.manager import JobManager
from app.lectures.store import LectureStore

log = logging.getLogger(__name__)


class LectureService:
    def __init__(self, store: LectureStore, http: httpx.AsyncClient, poll_seconds: float = 1.5) -> None:
        self.store, self.http, self.poll_seconds = store, http, poll_seconds
        self.tasks: dict[str, asyncio.Task] = {}
        self.result_tasks: dict[str, asyncio.Task] = {}

    async def start(self) -> None:
        self.store.start()
        for record in self.store.records.values():
            if record["status"] == "transcribing":
                self.track(record)
            saved = record.get("saved_job")
            if record.get("generation_job_id") and (not saved or saved["job_id"] != record["generation_job_id"]):
                record["generation_job_id"] = saved["job_id"] if saved else None
                self.store.save(record)

    async def stop(self) -> None:
        tasks = list(self.tasks.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        await asyncio.gather(*list(self.result_tasks.values()), return_exceptions=True)

    def track(self, record: dict[str, Any]) -> None:
        task = asyncio.create_task(self._transcribe(record))
        self.tasks[record["id"]] = task
        task.add_done_callback(lambda _: self.tasks.pop(record["id"], None))

    def watch_job(self, record: dict[str, Any], job: Job, manager: JobManager) -> None:
        async def save_result() -> None:
            assert job.task is not None
            try:
                await job.task
                if job.status != "completed" or record.get("generation_job_id") != job.id:
                    return
                saved = copy.deepcopy(job.view())
                files = self.store.root / record["id"] / job.id
                for material in saved["result"]["materials"]:
                    body = material.get("body") or {}
                    for key in ("pdf_url", "video_url", "poster_url"):
                        value = body.get(key)
                        prefix = f"/api/v1/jobs/{job.id}/files/"
                        if isinstance(value, str) and value.startswith(prefix):
                            name = value[len(prefix):]
                            if name not in _FILES:
                                continue
                            files.mkdir(parents=True, exist_ok=True, mode=0o700)
                            target = files / name
                            if not target.exists():
                                shutil.copy2(manager.root / job.id / name, target)
                            body[key] = f"/api/v1/lectures/{record['id']}/files/{job.id}/{name}"
                record["saved_job"] = saved
                self.store.save(record)
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                log.error("Could not save lecture results: %s", type(exc).__name__)
                record["results_save_failed"] = True
                self.store.save(record)

        task = asyncio.create_task(save_result())
        self.result_tasks[record["id"]] = task
        task.add_done_callback(lambda _: self.result_tasks.pop(record["id"], None))

    def saved_job(self, job_id: str, owner: str) -> dict[str, Any] | None:
        return next((r["saved_job"] for r in self.store.records.values()
                     if r.get("owner") == owner and (r.get("saved_job") or {}).get("job_id") == job_id), None)

    def discard_job(self, job_id: str) -> None:
        for record in self.store.records.values():
            saved = record.get("saved_job") or {}
            changed = False
            if saved.get("job_id") == job_id:
                files = self.store.root / record["id"] / job_id
                if files.exists():
                    shutil.rmtree(files)
                record["saved_job"] = None
                changed = True
            if record.get("generation_job_id") == job_id:
                record["generation_job_id"] = None
                changed = True
            if changed:
                self.store.save(record)

    async def request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        try:
            response = await self.http.request(method, path, **kwargs)
        except httpx.RequestError as exc:
            raise AppError(503, "upstream_unavailable", "Transcription service unavailable", retryable=True) from exc
        if response.is_error:
            try:
                problem = response.json()
                code = problem["code"]
            except (ValueError, TypeError, KeyError):
                raise AppError(503, "upstream_unavailable", "Transcription service unavailable", retryable=True)
            raise AppError(response.status_code, code, problem.get("title", "Transcription failed"),
                           problem.get("detail"), problem.get("retryable", False),
                           problem.get("retry_after_seconds"))
        return response

    async def _transcribe(self, record: dict[str, Any]) -> None:
        try:
            job_id = record.get("transcription_job_id")
            if not job_id:
                body = {"lecture_id": record["id"], "audio_path": f"/storage/lectures/local/{record['audio_name']}",
                        "model": record["model"], "language": record["language"],
                        "speaker_detection": record.get("speaker_detection", False)}
                if record.get("engine"):
                    body["engine"] = record["engine"]
                for attempt in range(21):
                    try:
                        accepted = (await self.request("POST", "/api/v1/transcribe", json=body)).json()
                        job_id = accepted["job_id"]
                        if accepted.get("lecture_id") != record["id"] or not isinstance(job_id, str) or "/" in job_id:
                            raise AppError(502, "transcription_failed", "Invalid transcription response")
                        break
                    except AppError as exc:
                        if exc.status != 503 or attempt == 20:
                            raise
                        record["message"] = "Waiting for the transcription service to be ready"
                        self.store.save(record)
                        await asyncio.sleep(exc.retry_after_seconds or 10)
                record["transcription_job_id"] = job_id
                self.store.save(record)
            while True:
                status = (await self.request("GET", f"/api/v1/transcribe/{job_id}")).json()
                if status.get("job_id") != job_id or status.get("lecture_id") != record["id"]:
                    raise AppError(502, "transcription_failed", "Invalid transcription response")
                record["progress"] = status["progress"]
                record["message"] = status.get("message")
                if status["status"] == "completed":
                    result = (await self.request("GET", f"/api/v1/transcribe/{job_id}/result")).json()
                    if result.get("job_id") != job_id or result.get("lecture_id") != record["id"]:
                        raise AppError(502, "transcription_failed", "Invalid transcription response")
                    record["original"] = result
                    record["status"] = "transcribed"
                    record["message"] = None
                    self.store.save(record)
                    return
                if status["status"] in ("failed", "cancelled"):
                    record["status"] = "failed"
                    record["error"] = status.get("error") or AppError(500, "transcription_failed", "Transcription failed").problem()
                    self.store.save(record)
                    return
                self.store.save(record)
                await asyncio.sleep(self.poll_seconds)
        except asyncio.CancelledError:
            raise
        except AppError as exc:
            record["status"] = "failed"
            record["error"] = exc.problem()
            self.store.save(record)
        except Exception as exc:
            log.error("Transcription task failed: %s", type(exc).__name__)
            record["status"] = "failed"
            record["error"] = AppError(500, "internal_error", "Transcription failed").problem()
            self.store.save(record)

    async def remove(self, record: dict[str, Any]) -> None:
        tasks = [task for task in (self.tasks.get(record["id"]), self.result_tasks.get(record["id"])) if task]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        if record.get("transcription_job_id"):
            try:
                await self.request("DELETE", f"/api/v1/transcribe/{record['transcription_job_id']}")
            except AppError:
                pass
        self.store.remove(record)


def view(record: dict[str, Any]) -> dict[str, Any]:
    metadata = (record.get("original") or {}).get("metadata") or {}
    return {"id": record["id"], "title": record["title"], "status": record["status"],
            "progress": record.get("progress", 0), "message": record.get("message"),
            "model": record["model"], "language": record["language"],
            "duration_seconds": metadata.get("duration_seconds"), "quality_flag": metadata.get("quality_flag"),
            "overall_confidence": metadata.get("overall_confidence"), "speakers_detected": metadata.get("speakers_detected"),
            "transcript_edited": record.get("edited_text") is not None, "error": record.get("error"),
            "generation_job_id": record.get("generation_job_id"), "results_save_failed": record.get("results_save_failed", False),
            "created_at": record["created_at"]}
