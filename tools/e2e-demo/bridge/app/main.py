"""Mosaic end-to-end demo bridge.

Dev-only glue between transcription-service and content-engine so the full lecture flow can be shown
before the Backend exists. Not a contract; delete once Backend /lectures/{id}/process lands.
Run: uvicorn app.main:app --port 8090
"""

from __future__ import annotations

from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .clients import EngineClient, TranscriptionClient
from .errors import BridgeError
from .routes import router
from .settings import Settings, get_settings
from .store import Store

_PROBLEM = "application/problem+json"


def create_app(settings: Settings | None = None,
               transcription_transport: httpx.AsyncBaseTransport | None = None,
               engine_transport: httpx.AsyncBaseTransport | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        timeout = httpx.Timeout(settings.upstream_timeout_seconds, connect=5.0)
        t_http = httpx.AsyncClient(base_url=settings.transcription_service_url, timeout=timeout,
                                   transport=transcription_transport)
        e_http = httpx.AsyncClient(base_url=settings.content_engine_url, timeout=timeout,
                                   transport=engine_transport)
        app.state.settings = settings
        app.state.store = Store()
        app.state.transcription = TranscriptionClient(t_http)
        app.state.engine = EngineClient(e_http)
        try:
            yield
        finally:
            for lecture_id in list(app.state.store.tasks):
                app.state.store.cancel_tasks(lecture_id)
            await t_http.aclose()
            await e_http.aclose()

    app = FastAPI(title="Mosaic e2e demo bridge (dev only)", lifespan=lifespan)

    @app.exception_handler(BridgeError)
    async def _bridge_error(_: Request, exc: BridgeError) -> JSONResponse:
        headers = {"Retry-After": str(exc.retry_after_seconds)} if exc.retry_after_seconds else None
        return JSONResponse(exc.problem(), status_code=exc.status, media_type=_PROBLEM, headers=headers)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        # Validation errors are 400, not FastAPI's default 422 (contracts/README.md convention).
        errors = [{"field": "/" + "/".join(str(p) for p in e["loc"][1:]), "message": e["msg"]}
                  for e in exc.errors()]
        err = BridgeError(400, "validation_failed", "Request validation failed", errors=errors or None)
        return JSONResponse(err.problem(), status_code=400, media_type=_PROBLEM)

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = "not_found" if exc.status_code == 404 else "validation_failed"
        err = BridgeError(exc.status_code, code, str(exc.detail))
        return JSONResponse(err.problem(), status_code=exc.status_code, media_type=_PROBLEM)

    app.include_router(router)
    return app


app = create_app()
