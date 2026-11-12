"""The demo's /api/demo routes. Demo-only, NOT a contract: the real flow is Backend
/api/v1/lectures/* (contracts/openapi/backend.yaml)."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Annotated, Any

from fastapi import APIRouter, File, Form, Request, Response, UploadFile
from fastapi.responses import StreamingResponse

from .clients import EngineClient, TranscriptionClient
from .errors import BridgeError, UpstreamError, conflict, not_found, validation
from .pipeline import run_generation, run_transcription
from .schemas import (AUDIO_EXTENSIONS, ENGINES, INDIC_LANGUAGES, VIDEO_FORMATS, GenerateRequest,
                      TranscriptEdit)
from .settings import Settings
from .store import Generation, Lecture, Store, new_lecture_id

router = APIRouter(prefix="/api/demo")
_FILE_NAMES = {"slides.pdf", "animation.mp4", "narrated_video.mp4", "poster.jpg"}


def _state(request: Request) -> tuple[Store, Settings, TranscriptionClient, EngineClient]:
    s = request.app.state
    return s.store, s.settings, s.transcription, s.engine


def _lecture(store: Store, lecture_id: str) -> Lecture:
    lecture = store.get(lecture_id)
    if lecture is None:
        raise not_found()
    return lecture


@router.get("/health")
async def health(request: Request) -> dict[str, Any]:
    _, _, transcription, engine = _state(request)
    t, e = await asyncio.gather(transcription.healthy(), engine.healthy())
    return {"status": "ok", "transcription_service": t, "content_engine": e}


@router.get("/lectures")
async def list_lectures(request: Request) -> dict[str, Any]:
    store, *_ = _state(request)
    return {"items": [l.view() for l in store.all()]}


@router.post("/lectures", status_code=202)
async def create_lecture(
    request: Request,
    audio: Annotated[UploadFile, File()],
    model: Annotated[str, Form()],
    language: Annotated[str, Form()],
    title: Annotated[str, Form(max_length=120)] = "",
    engine: Annotated[str | None, Form()] = None,
) -> dict[str, Any]:
    store, settings, transcription, _ = _state(request)

    # The same model/language/engine rules transcription.yaml enforces, checked here so the UI gets a 400.
    if model not in ("english", "indic"):
        raise validation("model must be english or indic", "/model")
    if model == "english" and language != "en":
        raise validation("The english model requires language en", "/language")
    if model == "indic" and language not in INDIC_LANGUAGES:
        raise validation("The indic model requires hi, kn, te or ta", "/language")
    engine = engine or None
    if engine is not None and (model != "indic" or engine not in ENGINES):
        raise validation("engine is only allowed with the indic model", "/engine")

    filename = audio.filename or ""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in AUDIO_EXTENSIONS:
        raise BridgeError(415, "unsupported_media_type", "Unsupported media type",
                          "Upload mp3, m4a, wav, ogg, flac or webm audio.")

    lecture_id = new_lecture_id()
    folder = settings.storage_path / "lectures" / settings.demo_teacher_id
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{lecture_id}.{ext}"
    written = 0
    try:
        with target.open("wb") as fh:
            while chunk := await audio.read(1024 * 1024):
                written += len(chunk)
                if written > settings.max_upload_bytes:
                    raise BridgeError(413, "payload_too_large", "Payload too large",
                                      "Audio files are limited to 200 MB.")
                fh.write(chunk)
    except BaseException:
        target.unlink(missing_ok=True)
        raise
    if written == 0:
        target.unlink(missing_ok=True)
        raise validation("The audio file is empty", "/audio")

    lecture = Lecture(
        id=lecture_id,
        title=title.strip() or filename.rsplit(".", 1)[0][:120] or "Untitled lecture",
        model=model, language=language, engine=engine, audio_file=target,
        audio_contract_path=f"/storage/lectures/{settings.demo_teacher_id}/{lecture_id}.{ext}",
    )
    store.add(lecture)
    store.track(lecture.id, asyncio.create_task(run_transcription(lecture, transcription, settings)))
    return lecture.view()


@router.get("/lectures/{lecture_id}")
async def get_lecture(lecture_id: str, request: Request) -> dict[str, Any]:
    store, *_ = _state(request)
    return _lecture(store, lecture_id).view()


@router.get("/lectures/{lecture_id}/transcript")
async def get_transcript(lecture_id: str, request: Request) -> dict[str, Any]:
    store, *_ = _state(request)
    lecture = _lecture(store, lecture_id)
    if lecture.effective_text is None:
        raise conflict("The transcript is not ready yet.")
    return {"original": lecture.transcript, "edited_text": lecture.edited_text,
            "effective_text": lecture.effective_text,
            "edited_at": lecture.edited_at.isoformat() if lecture.edited_at else None}


@router.put("/lectures/{lecture_id}/transcript")
async def put_transcript(lecture_id: str, body: TranscriptEdit, request: Request) -> dict[str, Any]:
    store, *_ = _state(request)
    lecture = _lecture(store, lecture_id)
    if lecture.status not in ("transcribed", "ready", "failed"):
        raise conflict("The transcript can be edited once transcription has finished.")
    lecture.edited_text = body.text
    lecture.edited_at = datetime.now(timezone.utc)
    return await get_transcript(lecture_id, request)


@router.post("/lectures/{lecture_id}/generate", status_code=202)
async def generate(lecture_id: str, body: GenerateRequest, request: Request) -> dict[str, Any]:
    store, settings, _, engine = _state(request)
    lecture = _lecture(store, lecture_id)
    if lecture.status not in ("transcribed", "ready"):
        raise conflict("Materials can be generated once the transcript is ready and nothing else is running.")
    if len(set(body.formats)) != len(body.formats):
        raise validation("formats must be unique", "/formats")
    if body.output_language != "en" and VIDEO_FORMATS.intersection(body.formats):
        raise validation("Animation and narrated video are English-only for now", "/formats")
    text = lecture.effective_text or ""
    if not text.strip():
        raise validation("The transcript is empty. Edit it before generating.", "/transcript")
    if len(text) > settings.max_transcript_chars:
        raise validation(f"The transcript has {len(text):,} characters; the content engine accepts at most "
                         f"{settings.max_transcript_chars:,}. Shorten it before generating.", "/transcript")

    request_body = body.model_dump()
    try:
        job = await engine.create_job(transcript_text=text, **request_body)
    except UpstreamError as exc:
        raise BridgeError(exc.status, exc.code, str(exc.problem.get("title", "Upstream error")),
                          exc.problem.get("detail"), bool(exc.problem.get("retryable")),
                          exc.problem.get("retry_after_seconds")) from exc
    lecture.generation = Generation(request=request_body, job_id=job["job_id"], status=job["status"],
                                    stage=job.get("stage"))
    store.track(lecture.id, asyncio.create_task(run_generation(lecture, engine, settings)))
    return lecture.view()


@router.get("/lectures/{lecture_id}/materials")
async def get_materials(lecture_id: str, request: Request) -> dict[str, Any]:
    store, *_ = _state(request)
    lecture = _lecture(store, lecture_id)
    if lecture.generation is None:
        raise conflict("No materials have been generated for this lecture yet.")
    return {"generation": lecture.generation.view(), "materials": lecture.generation.materials}


@router.get("/lectures/{lecture_id}/files/{name}")
async def get_file(lecture_id: str, name: str, request: Request) -> StreamingResponse:
    store, _, _, engine = _state(request)
    lecture = _lecture(store, lecture_id)
    gen = lecture.generation
    if name not in _FILE_NAMES or gen is None or gen.job_id is None or gen.status != "completed":
        raise not_found("File not found")
    try:
        upstream = await engine.open_file(gen.job_id, name)
    except UpstreamError as exc:
        raise not_found("File not found") from exc

    async def body():
        try:
            async for chunk in upstream.aiter_bytes():
                yield chunk
        finally:
            await upstream.aclose()

    headers = {k: v for k, v in upstream.headers.items() if k.lower() in ("content-length", "content-type")}
    return StreamingResponse(body(), media_type=upstream.headers.get("content-type"), headers=headers)


@router.delete("/lectures/{lecture_id}", status_code=204)
async def delete_lecture(lecture_id: str, request: Request) -> Response:
    store, _, transcription, engine = _state(request)
    lecture = store.remove(lecture_id)
    if lecture is None:
        raise not_found()
    # Cancel or discard upstream jobs; a 404 just means they are already gone.
    if lecture.transcription_job_id:
        try:
            await transcription.delete(lecture.transcription_job_id)
        except UpstreamError:
            pass
    if lecture.generation and lecture.generation.job_id:
        try:
            await engine.delete_job(lecture.generation.job_id)
        except UpstreamError:
            pass
    lecture.audio_file.unlink(missing_ok=True)
    return Response(status_code=204)
