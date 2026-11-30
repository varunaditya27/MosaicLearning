"""RFC 9457 problem+json responses with the stable codes from contracts/schemas/error.json."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

log = logging.getLogger(__name__)

PROBLEM_JSON = "application/problem+json"

# The title is the same for every occurrence of a code (error.json).
TITLES: dict[str, str] = {
    "validation_failed": "Validation failed",
    "unauthenticated": "Unauthenticated",
    "forbidden": "Forbidden",
    "not_found": "Not found",
    "conflict": "Conflict",
    "idempotency_conflict": "Idempotency conflict",
    "upstream_unavailable": "Upstream unavailable",
    "internal_error": "Internal error",
    "payload_too_large": "Payload too large",
    "unsupported_media_type": "Unsupported media type",
    "transcription_failed": "Transcription failed",
    "rate_limited": "Rate limited",
    "generation_failed": "Generation failed",
    "job_cancelled": "Job cancelled",
}


def problem(
    status: int,
    code: str,
    detail: str | None = None,
    *,
    retryable: bool = False,
    errors: list[dict[str, str]] | None = None,
    retry_after_seconds: int | None = None,
) -> dict[str, Any]:
    body: dict[str, Any] = {"type": "about:blank", "title": TITLES[code], "status": status, "code": code, "retryable": retryable}
    if detail:
        body["detail"] = detail
    if errors:
        body["errors"] = errors
    if retry_after_seconds is not None:
        body["retry_after_seconds"] = retry_after_seconds
    return body


class ProblemError(Exception):
    """Raise from an endpoint to return a problem+json response."""

    def __init__(self, status: int, code: str, detail: str | None = None, **kwargs: Any) -> None:
        super().__init__(detail or code)
        self.body = problem(status, code, detail, **kwargs)

    @property
    def status(self) -> int:
        return self.body["status"]


def validation_error(field: str, message: str) -> ProblemError:
    return ProblemError(400, "validation_failed", "Request is invalid.", errors=[{"field": field, "message": message}])


def _respond(body: dict[str, Any]) -> JSONResponse:
    headers = {"Retry-After": str(body["retry_after_seconds"])} if "retry_after_seconds" in body else None
    return JSONResponse(body, status_code=body["status"], media_type=PROBLEM_JSON, headers=headers)


def install_handlers(app: FastAPI) -> None:
    @app.exception_handler(ProblemError)
    async def _problem(_: Request, exc: ProblemError) -> JSONResponse:
        return _respond(exc.body)

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        # The contract uses 400 where FastAPI defaults to 422, and a JSON Pointer for the field.
        errors = [{"field": "/" + "/".join(str(p) for p in e["loc"][1:]), "message": e["msg"]} for e in exc.errors()]
        return _respond(problem(400, "validation_failed", "Request is invalid.", errors=errors))

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = {404: "not_found", 405: "not_found"}.get(exc.status_code, "internal_error")
        return _respond(problem(exc.status_code if code != "internal_error" else 500, code))

    @app.exception_handler(Exception)
    async def _unexpected(_: Request, exc: Exception) -> JSONResponse:
        log.exception("unhandled error", exc_info=exc)
        return _respond(problem(500, "internal_error"))
