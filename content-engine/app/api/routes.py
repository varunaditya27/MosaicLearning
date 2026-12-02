from __future__ import annotations

import asyncio
import json
import re
import shutil
import time

import tempfile
from pathlib import Path
from typing import Literal

import httpx
from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from app.render.slides import render_slides_pdf

from app.errors import AppError
from app.jobs import JobManager
from app.api.schemas import JobRequest

router = APIRouter(prefix="/api/v1")
_FILES = {"animation.mp4": "video/mp4", "narrated_video.mp4": "video/mp4", "poster.jpg": "image/jpeg",
          "slides.pdf": "application/pdf"}


def _manager(request: Request) -> JobManager:
    return request.app.state.manager


def current_owner(request: Request) -> str:
    """The teacher the caller acts for. The web app's proxy and the backend set this header and nothing else can reach
    this service, so it is trusted; a request without it is refused rather than treated as anyone's."""
    value = request.headers.get("x-mosaic-teacher", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", value):
        raise AppError(401, "unauthenticated", "No teacher given", "Send the X-Mosaic-Teacher header.")
    return value


@router.get("/health")
async def health(request: Request) -> dict:
    m = _manager(request)
    speech = False
    if m.speech is not None:
        try:
            speech = (await m.speech.get("/api/v1/health", timeout=3)).status_code == 200
        except httpx.HTTPError:
            pass
    return {"status": "ok", "llm_provider": m.settings.llm_provider, "speech_service": speech,
            "ffmpeg": shutil.which("ffmpeg") is not None,
            "kokoro_files": not m.narrator.missing_files(),
            "max_transcript_chars": m.settings.max_transcript_chars,
            "exports_writable": m.exports_writable()}


@router.post("/jobs", status_code=202)
async def create_job(body: JobRequest, request: Request, response: Response, owner: str = Depends(current_owner)) -> dict:
    job = _manager(request).submit(body, owner)
    response.headers["Location"] = f"/api/v1/jobs/{job.id}"
    return job.view()


@router.get("/jobs/{job_id}")
async def get_job(job_id: str, request: Request, owner: str = Depends(current_owner)) -> dict:
    manager = _manager(request)
    if job_id in manager.jobs:
        job = manager.get(job_id, owner)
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
    saved = request.app.state.lectures.saved_job(job_id, owner)
    if saved is not None:
        return saved
    return manager.get(job_id, owner).view()


@router.get("/jobs/{job_id}/stream")
async def stream_job(job_id: str, request: Request, owner: str = Depends(current_owner)) -> StreamingResponse:
    """The job as server-sent events: one `job` event with the full view whenever it changes, ending after the last one.
    The first view is read before streaming starts, so an unknown job is the same 404 as the polling route."""
    view = await get_job(job_id, request, owner)

    async def events():
        nonlocal view
        last, beat = None, time.monotonic()
        yield "retry: 1500\n\n"
        while True:
            text = json.dumps(view)
            if text != last:
                last, beat = text, time.monotonic()
                yield f"event: job\ndata: {text}\n\n"
            if view["status"] in ("completed", "failed", "cancelled"):
                return
            await asyncio.sleep(1)
            try:
                view = await get_job(job_id, request, owner)
            except AppError:
                return  # the job was deleted while the stream was open
            if time.monotonic() - beat >= 15:
                beat = time.monotonic()
                yield ": keep-alive\n\n"

    return StreamingResponse(events(), media_type="text/event-stream", headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"})


@router.delete("/jobs/{job_id}", status_code=204)
async def delete_job(job_id: str, request: Request, owner: str = Depends(current_owner)) -> Response:
    manager = _manager(request)
    if job_id in manager.jobs:
        manager.get(job_id, owner)
    elif request.app.state.lectures.saved_job(job_id, owner) is None:
        raise AppError(404, "not_found", "Job not found", "Unknown or expired job id.")
    request.app.state.lectures.discard_job(job_id)
    if job_id in manager.jobs:
        manager.cancel_or_discard(job_id)
    return Response(status_code=204)


@router.get("/jobs/{job_id}/files/{name}")
async def get_file(job_id: str, name: str, request: Request, owner: str = Depends(current_owner)) -> FileResponse:
    m = _manager(request)
    job = m.get(job_id, owner)
    path = m.root / job.id / name
    if name not in _FILES or job.status != "completed" or not path.is_file():
        raise AppError(404, "not_found", "File not found")
    return FileResponse(path, media_type=_FILES[name])


class RenderSlides(BaseModel):
    """A slides body in the contract's shape (contracts/schemas/generated-content.json), from any generator."""

    model_config = ConfigDict(extra="forbid")
    body: dict
    grade: int = Field(ge=1, le=12)
    subject: str = Field(min_length=1, max_length=120)
    language: Literal["en", "hi", "kn", "te", "ta"] = "en"


@router.post("/render/slides-pdf", response_class=Response)
async def render_slides(spec: RenderSlides) -> Response:
    """The deck as the same 16:9 PDF the studio makes, for slides written elsewhere (the AI service)."""
    if not spec.body.get("slides"):
        raise AppError(400, "validation_failed", "The deck has no slides.")
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "slides.pdf"
        await asyncio.to_thread(render_slides_pdf, spec.body, spec.grade, spec.subject, out, spec.language)
        return Response(out.read_bytes(), media_type="application/pdf")
