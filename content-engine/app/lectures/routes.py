from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Literal
from uuid import uuid4

import httpx
from fastapi import APIRouter, Depends, File, Form, Request, Response, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

from app.api.schemas import JobRequest
from app.api.routes import _FILES, current_owner
from app.errors import AppError
from app.lectures.service import LectureService, view

router = APIRouter(prefix="/api/v1/lectures")
EXTENSIONS = {"mp3", "m4a", "wav", "ogg", "flac", "webm"}
MAX_AUDIO_BYTES = 200 * 1024 * 1024


class TranscriptEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=400_000)


def _service(request: Request) -> LectureService:
    return request.app.state.lectures


@router.get("")
async def list_lectures(request: Request, owner: str = Depends(current_owner)) -> dict:
    records = [r for r in _service(request).store.records.values() if r.get("owner") == owner]
    return {"items": [view(r) for r in sorted(records, key=lambda r: r["created_at"], reverse=True)]}


@router.get("/health")
async def transcription_health(request: Request) -> dict:
    try:
        response = await _service(request).http.get("/api/v1/health", timeout=3)
        return {"available": response.status_code == 200}
    except httpx.RequestError:
        return {"available": False}


@router.post("", status_code=202)
async def upload_lecture(request: Request, audio: Annotated[UploadFile, File()], owner: Annotated[str, Depends(current_owner)],
                         language: Annotated[Literal["en", "hi", "kn", "te", "ta"], Form()],
                         title: Annotated[str, Form(max_length=120)] = "",
                         speaker_detection: Annotated[bool, Form()] = False,
                         engine: Annotated[Literal["indic-conformer", "indic-whisper", "audiox-south"] | None, Form()] = None) -> dict:
    service = _service(request)
    filename = Path(audio.filename or "").name
    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if extension not in EXTENSIONS:
        raise AppError(415, "unsupported_media_type", "Unsupported audio format",
                       "Use mp3, m4a, wav, ogg, flac or webm.")
    if language == "en" and engine is not None:
        raise AppError(400, "validation_failed", "Engine override is only available for Indian languages")
    lecture_id = "lec_" + uuid4().hex
    audio_name = f"{lecture_id}.{extension}"
    target = service.store.audio / audio_name
    written = 0
    try:
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as out:
            while chunk := await audio.read(1024 * 1024):
                written += len(chunk)
                if written > MAX_AUDIO_BYTES:
                    raise AppError(413, "payload_too_large", "Audio file too large", "The limit is 200 MB.")
                out.write(chunk)
            out.flush()
            os.fsync(out.fileno())
        if not written:
            raise AppError(400, "validation_failed", "Audio file is empty")
        record = {"id": lecture_id, "owner": owner, "title": title.strip() or Path(filename).stem[:120] or "Untitled lecture",
                  "audio_name": audio_name, "model": "english" if language == "en" else "indic",
                  "language": language, "engine": engine, "speaker_detection": speaker_detection, "status": "transcribing", "progress": 0,
                  "created_at": datetime.now(timezone.utc).isoformat(), "original": None, "edited_text": None}
        service.store.save(record)
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    service.track(record)
    return view(record)


@router.get("/{lecture_id}")
async def get_lecture(lecture_id: str, request: Request, owner: str = Depends(current_owner)) -> dict:
    return view(_service(request).store.get(lecture_id, owner))


@router.get("/{lecture_id}/transcript")
async def get_transcript(lecture_id: str, request: Request, owner: str = Depends(current_owner)) -> dict:
    record = _service(request).store.get(lecture_id, owner)
    original = record.get("original")
    edited = record.get("edited_text")
    if original is None and edited is None:
        raise AppError(409, "conflict", "Transcript is not ready")
    return {"original": original, "edited_text": edited,
            "effective_text": edited if edited is not None else original["transcription"]["full_text"],
            "edited_at": record.get("edited_at")}


@router.put("/{lecture_id}/transcript")
async def edit_transcript(lecture_id: str, body: TranscriptEdit, request: Request, owner: str = Depends(current_owner)) -> dict:
    service = _service(request)
    record = service.store.get(lecture_id, owner)
    if record["status"] not in ("transcribed", "failed"):
        raise AppError(409, "conflict", "Transcript is not ready")
    if not body.text.strip():
        raise AppError(400, "validation_failed", "Transcript is empty")
    record["edited_text"] = body.text
    record["edited_at"] = datetime.now(timezone.utc).isoformat()
    record["status"] = "transcribed"
    record["error"] = None
    service.store.save(record)
    return await get_transcript(lecture_id, request, owner)


@router.post("/{lecture_id}/generate", status_code=202)
async def generate(lecture_id: str, body: JobRequest, request: Request, owner: str = Depends(current_owner)) -> dict:
    service = _service(request)
    record = service.store.get(lecture_id, owner)
    previous = request.app.state.manager.jobs.get(record.get("generation_job_id"))
    if (previous and previous.status in ("queued", "running")) or lecture_id in service.result_tasks:
        raise AppError(409, "conflict", "Generation is already running")
    transcript = await get_transcript(lecture_id, request, owner)
    effective = transcript["effective_text"]
    if not effective.strip():
        raise AppError(400, "validation_failed", "Transcript is empty")
    job = request.app.state.manager.submit(body.model_copy(update={"transcript_text": effective}), owner)
    record["generation_job_id"] = job.id
    record["results_save_failed"] = False
    try:
        service.store.save(record)
    except Exception:
        request.app.state.manager.cancel_or_discard(job.id)
        raise
    service.watch_job(record, job, request.app.state.manager)
    return job.view()


@router.get("/{lecture_id}/files/{job_id}/{name}")
async def get_saved_file(lecture_id: str, job_id: str, name: str, request: Request, owner: str = Depends(current_owner)) -> FileResponse:
    service = _service(request)
    record = service.store.get(lecture_id, owner)
    if name not in _FILES or (record.get("saved_job") or {}).get("job_id") != job_id:
        raise AppError(404, "not_found", "File not found")
    path = service.store.root / record["id"] / job_id / name
    if not path.is_file():
        raise AppError(404, "not_found", "File not found")
    return FileResponse(path, media_type=_FILES[name])


@router.delete("/{lecture_id}", status_code=204)
async def delete_lecture(lecture_id: str, request: Request, owner: str = Depends(current_owner)) -> Response:
    service = _service(request)
    record = service.store.get(lecture_id, owner)
    job_id = record.get("generation_job_id")
    if job_id in request.app.state.manager.jobs:
        request.app.state.manager.cancel_or_discard(job_id)
    await service.remove(record)
    return Response(status_code=204)
