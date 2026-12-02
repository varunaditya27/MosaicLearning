"""App factory. Entry point: app.main:app (port 8003, internal to the compose network)."""
from __future__ import annotations

import asyncio
import io
import logging
from contextlib import asynccontextmanager
from typing import Literal

import soundfile as sf
from fastapi import APIRouter, FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.config import get_settings
from app.errors import AppError
from app.voice import Voice

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
PROBLEM = "application/problem+json"


class Speak(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=4000)
    language: Literal["hi", "kn", "te", "ta"]


router = APIRouter(prefix="/api/v1")


@router.get("/health")
async def health(request: Request) -> dict:
    return {"status": "ok", "model_loaded": request.app.state.voice.loaded}


@router.post("/speak", response_class=Response)
async def speak(body: Speak, request: Request) -> Response:
    """The text spoken in the language's voice, as a mono WAV file. The words are never logged."""
    text = " ".join(body.text.split())
    if not text:
        raise AppError(400, "validation_failed", "Nothing to say")
    samples, rate = await request.app.state.voice.speak(text, body.language)
    out = io.BytesIO()
    sf.write(out, samples, rate, format="WAV", subtype="PCM_16")
    return Response(out.getvalue(), media_type="audio/wav")


def create_app(voice: Voice | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        settings = get_settings()
        if voice is None:
            from app.parler import ParlerModel
            app.state.voice = Voice(lambda: ParlerModel(settings.repo), settings.idle_seconds)
        else:
            app.state.voice = voice
        janitor = asyncio.create_task(app.state.voice.free_when_idle())
        try:
            yield
        finally:
            janitor.cancel()

    app = FastAPI(title="Mosaic Speech Service", version="0.1.0", lifespan=lifespan)
    app.include_router(router)

    def problem(status: int, code: str, title: str, **extra) -> JSONResponse:
        body = {"type": "about:blank", "title": title, "status": status, "code": code, "retryable": False, **extra}
        return JSONResponse(body, status_code=status, media_type=PROBLEM)

    @app.exception_handler(AppError)
    async def _app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(exc.problem(), status_code=exc.status, media_type=PROBLEM)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Field and message only: the submitted text must not be echoed back.
        errors = [{"field": "/" + "/".join(str(p) for p in e["loc"][1:]), "message": e["msg"]} for e in exc.errors()]
        return problem(400, "validation_failed", "Invalid request", errors=errors)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        return problem(exc.status_code, "not_found" if exc.status_code == 404 else "validation_failed", "Request failed")

    @app.exception_handler(Exception)
    async def _crash(_: Request, exc: Exception) -> JSONResponse:
        logging.getLogger(__name__).error("unhandled %s", type(exc).__name__)
        return problem(500, "internal_error", "Unexpected error")

    return app


app = create_app()
