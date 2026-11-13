from __future__ import annotations

import shutil

from fastapi import APIRouter, Request, Response
from fastapi.responses import FileResponse

from app.errors import AppError
from app.jobs import JobManager
from app.api.schemas import JobRequest

router = APIRouter(prefix="/api/v1")
_FILES = {"animation.mp4": "video/mp4", "narrated_video.mp4": "video/mp4", "poster.jpg": "image/jpeg",
          "slides.pdf": "application/pdf"}


def _manager(request: Request) -> JobManager:
    return request.app.state.manager


@router.get("/health")
async def health(request: Request) -> dict:
    m = _manager(request)
    return {"status": "ok", "llm_provider": m.settings.llm_provider,
            "ffmpeg": shutil.which("ffmpeg") is not None,
            "kokoro_files": not m.narrator.missing_files(),
            "max_transcript_chars": m.settings.max_transcript_chars,
            "exports_writable": m.exports_writable()}


@router.post("/jobs", status_code=202)
async def create_job(body: JobRequest, request: Request, response: Response) -> dict:
    job = _manager(request).submit(body)
    response.headers["Location"] = f"/api/v1/jobs/{job.id}"
    return job.view()


@router.get("/jobs/{job_id}")
async def get_job(job_id: str, request: Request) -> dict:
    manager = _manager(request)
    if job_id in manager.jobs:
        job = manager.jobs[job_id]
        result = job.view()
        for record in request.app.state.lectures.store.records.values():
            if record.get("generation_job_id") == job_id:
                pending = request.app.state.lectures.result_tasks.get(record["id"])
                if job.status == "completed" and pending and not pending.done():
                    result.update(status="running", stage="saving")
                if record.get("results_save_failed"):
                    result["results_save_failed"] = True
                break
        return result
    saved = request.app.state.lectures.saved_job(job_id)
    if saved is not None:
        return saved
    return manager.get(job_id).view()


@router.delete("/jobs/{job_id}", status_code=204)
async def delete_job(job_id: str, request: Request) -> Response:
    manager = _manager(request)
    if job_id not in manager.jobs and request.app.state.lectures.saved_job(job_id) is None:
        manager.get(job_id)
    request.app.state.lectures.discard_job(job_id)
    if job_id in manager.jobs:
        manager.cancel_or_discard(job_id)
    return Response(status_code=204)


@router.get("/jobs/{job_id}/files/{name}")
async def get_file(job_id: str, name: str, request: Request) -> FileResponse:
    m = _manager(request)
    job = m.get(job_id)
    path = m.root / job.id / name
    if name not in _FILES or job.status != "completed" or not path.is_file():
        raise AppError(404, "not_found", "File not found")
    return FileResponse(path, media_type=_FILES[name])
