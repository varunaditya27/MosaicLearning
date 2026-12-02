from __future__ import annotations

import logging
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import get_settings
from app.errors import AppError
from app.jobs import JobManager
from app.llm import build_llm
from app.render.video.tts import Narrator
from app.api.routes import router
from app.lectures.routes import router as lecture_router
from app.lectures.service import LectureService
from app.lectures.store import LectureStore

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logging.getLogger("phonemizer").setLevel(logging.ERROR)  # warns on every line where the voice splits words differently
PROBLEM = "application/problem+json"


def create_app(transcription_transport: httpx.AsyncBaseTransport | None = None,
               speech_transport: httpx.AsyncBaseTransport | None = None) -> FastAPI:
    settings = get_settings()  # raises at startup if .env is missing or inconsistent

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        narrator = Narrator(settings.kokoro_model_path, settings.kokoro_voices_path, settings.kokoro_voice,
                            settings.kokoro_speed)
        logging.getLogger(__name__).info("LLM: %s, up to %d retries per call (LLM_MAX_RETRIES)", settings.llm_provider, settings.llm_max_retries)
        speech = (httpx.AsyncClient(base_url=settings.speech_service_url, timeout=300, transport=speech_transport)
                  if settings.speech_service_url else None)
        app.state.manager = JobManager(settings, build_llm(settings), narrator, speech)
        await app.state.manager.start()
        async with httpx.AsyncClient(base_url=settings.transcription_service_url, timeout=60,
                                     transport=transcription_transport) as transcription:
            store = LectureStore(settings.lecture_dir or settings.data_dir / "lectures",
                                 settings.storage_path or settings.data_dir / "storage")
            app.state.lectures = LectureService(store, transcription)
            await app.state.lectures.start()
            try:
                yield
            finally:
                await app.state.manager.stop()
                await app.state.lectures.stop()
                if speech:
                    await speech.aclose()

    app = FastAPI(title="Mosaic Content Engine", version="0.1.0", lifespan=lifespan)
    app.include_router(router)
    app.include_router(lecture_router)

    def problem(status: int, code: str, title: str, **extra) -> JSONResponse:
        body = {"type": "about:blank", "title": title, "status": status, "code": code,
                "retryable": False, **extra}
        return JSONResponse(body, status_code=status, media_type=PROBLEM)

    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(exc.problem(), status_code=exc.status, media_type=PROBLEM)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Only field + message: the submitted values (a transcript) must not be echoed back.
        errors = [{"field": "/" + "/".join(str(p) for p in e["loc"][1:]), "message": e["msg"]}
                  for e in exc.errors()]
        return problem(400, "validation_failed", "Invalid request", errors=errors)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        codes = {404: "not_found", 413: "payload_too_large", 415: "unsupported_media_type"}
        return problem(exc.status_code, codes.get(exc.status_code, "validation_failed"), "Request failed")

    @app.exception_handler(Exception)
    async def _crash(_: Request, exc: Exception) -> JSONResponse:
        logging.getLogger(__name__).error("unhandled %s", type(exc).__name__)
        return problem(500, "internal_error", "Unexpected error")

    return app


app = create_app()
