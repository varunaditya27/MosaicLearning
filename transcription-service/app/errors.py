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

# Title is the same for every occurrence of a code (error.json).
TITLES: dict[str, str] = {
    "validation_failed": "Validation failed",
    "not_found": "Not found",
    "conflict": "Conflict",
    "upstream_unavailable": "Upstream unavailable",
    "transcription_failed": "Transcription failed",
    "internal_error": "Internal error",
}


def problem(
    status: int,
    code: str,
    detail: str | None = None,
    *,
    retryable: bool = False,
    retry_after_seconds: int | None = None,
    errors: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    body: dict[str, Any] = {
        "type": "about:blank",
        "title": TITLES[code],
        "status": status,
        "code": code,
        "retryable": retryable,
    }
    if detail:
        body["detail"] = detail
    if retry_after_seconds is not None:
        body["retry_after_seconds"] = retry_after_seconds
    if errors:
        body["errors"] = errors
    return body


class ProblemError(Exception):
    """Raise from an endpoint to return a problem+json response."""

    def __init__(self, status: int, code: str, detail: str | None = None, **kwargs: Any) -> None:
        super().__init__(detail or code)
        self.body = problem(status, code, detail, **kwargs)

    @property
    def status(self) -> int:
        return self.body["status"]


def validation_error(field: str, message: str, detail: str | None = None) -> ProblemError:
    return ProblemError(400, "validation_failed", detail or message, errors=[{"field": field, "message": message}])


class TranscriptionFailed(Exception):
    """The job cannot produce a transcript (undecodable audio, too long, engine failure)."""

    def __init__(self, detail: str, *, retryable: bool = False) -> None:
        super().__init__(detail)
        self.detail = detail
        self.retryable = retryable

    def to_problem(self) -> dict[str, Any]:
        # The embedded error of a failed job (see fixtures/transcription/status.failed.json).
        return problem(422, "transcription_failed", self.detail, retryable=self.retryable)


class JobCancelled(Exception):
    """Raised inside the pipeline when the job's cancel flag is set."""


def _response(body: dict[str, Any], headers: dict[str, str] | None = None) -> JSONResponse:
    return JSONResponse(body, status_code=body["status"], media_type=PROBLEM_JSON, headers=headers)


def _pointer(loc: tuple[Any, ...]) -> str:
    parts = [str(p) for p in loc[1:]] if loc and loc[0] in ("body", "path", "query") else [str(p) for p in loc]
    return "".join("/" + p.replace("~", "~0").replace("/", "~1") for p in parts)


def install_handlers(app: FastAPI) -> None:
    @app.exception_handler(ProblemError)
    async def _problem(_: Request, exc: ProblemError) -> JSONResponse:
        headers = None
        if "retry_after_seconds" in exc.body:
            headers = {"Retry-After": str(exc.body["retry_after_seconds"])}
        return _response(exc.body, headers)

    # Contract: validation errors are 400, never FastAPI's default 422.
    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        errors = [{"field": _pointer(tuple(e.get("loc", ()))), "message": e.get("msg", "invalid")} for e in exc.errors()]
        detail = "Request body does not match the contract."
        return _response(problem(400, "validation_failed", detail, errors=errors))

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        if exc.status_code == 404:
            return _response(problem(404, "not_found", "No such route."))
        if 400 <= exc.status_code < 500:
            # The error code set is closed; other 4xx (e.g. 405) are request problems.
            return _response(problem(exc.status_code, "validation_failed", str(exc.detail)))
        return _response(problem(exc.status_code, "internal_error"))

    @app.exception_handler(Exception)
    async def _unhandled(_: Request, exc: Exception) -> JSONResponse:
        log.exception("unhandled error: %s", type(exc).__name__)
        return _response(problem(500, "internal_error", "Unexpected server error."))
