"""POST/GET/DELETE /api/v1/transcribe..., exactly as contracts/openapi/transcription.yaml."""

from __future__ import annotations

import os

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse

from app.engines.registry import DIARIZER, engine_name_for
from app.errors import ProblemError, validation_error
from app.jobs.runner import QueueFull
from app.jobs.store import ActiveJobExists
from app.schemas import JobAccepted, SubmitRequest, dump
from app.storage import resolve_audio_path

router = APIRouter(prefix="/api/v1/transcribe", tags=["transcribe"])


def _unavailable(request: Request, detail: str) -> ProblemError:
    secs = request.app.state.settings.retry_after_seconds
    return ProblemError(503, "upstream_unavailable", detail, retryable=True, retry_after_seconds=secs)


@router.post("", status_code=202)
async def submit(body: SubmitRequest, request: Request) -> JSONResponse:
    st = request.app.state
    errs = body.combination_errors()
    if errs:
        raise ProblemError(
            400, "validation_failed", f"{errs[0][0].lstrip('/')} {errs[0][1]}.",
            errors=[{"field": f, "message": m} for f, m in errs],
        )

    path = resolve_audio_path(body.audio_path, st.settings.storage_path)
    if path is None:
        raise validation_error("/audio_path", "must point inside /storage/lectures")
    if not path.is_file() or not os.access(path, os.R_OK):
        raise ProblemError(404, "not_found", "No file at the given audio_path.")

    if st.store.active_for(body.lecture_id) is not None:
        raise ProblemError(409, "conflict", "An active job already exists for this lecture.")

    needed = [engine_name_for(body.model, body.engine, st.settings)]
    if body.speaker_detection:
        needed.append(DIARIZER)
    for name in needed:
        state = st.registry.ensure_loading(name)
        if state == "loading":
            raise _unavailable(request, "ASR models are still loading.")
        if state == "failed":
            raise _unavailable(request, f"Model '{name}' is not available on this service.")

    try:
        st.runner.check_capacity()
    except QueueFull:
        raise _unavailable(request, "The service is busy; too many queued jobs.") from None

    try:
        job = st.store.create(body.lecture_id, body.model_dump(mode="json"))
    except ActiveJobExists:
        raise ProblemError(409, "conflict", "An active job already exists for this lecture.") from None
    st.runner.enqueue(job)
    return JSONResponse(dump(JobAccepted(job_id=job.job_id, lecture_id=job.lecture_id)), status_code=202)


def _job_or_404(request: Request, job_id: str):
    job = request.app.state.store.get(job_id)
    if job is None:
        raise ProblemError(404, "not_found", "No such transcription job.")
    return job


@router.get("/{job_id}")
async def status(job_id: str, request: Request) -> JSONResponse:
    return JSONResponse(_job_or_404(request, job_id).status_body())


@router.delete("/{job_id}", status_code=204)
async def cancel(job_id: str, request: Request) -> Response:
    if not request.app.state.store.cancel_or_discard(job_id):
        raise ProblemError(404, "not_found", "No such transcription job.")
    return Response(status_code=204)


@router.get("/{job_id}/result")
async def result(job_id: str, request: Request) -> JSONResponse:
    job = _job_or_404(request, job_id)
    if job.status != "completed" or job.result is None:
        raise ProblemError(409, "conflict", "The transcription is not completed.")
    return JSONResponse(job.result)
