"""RFC 9457 problem+json with the stable codes from contracts/schemas/error.json."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.llm.gemini import LLMUnavailable
from app.retrieval.types import ConceptNotFound, RetrievalError

log = logging.getLogger(__name__)

TITLES = {
    "validation_failed": "Validation failed",
    "not_found": "Not found",
    "upstream_unavailable": "Upstream unavailable",
    "internal_error": "Internal error",
}


def problem(status: int, code: str, detail: str | None = None, *, retryable: bool = False,
            errors: list[dict[str, str]] | None = None) -> dict[str, Any]:
    body: dict[str, Any] = {"type": "about:blank", "title": TITLES[code], "status": status, "code": code, "retryable": retryable}
    if detail:
        body["detail"] = detail
    if errors:
        body["errors"] = errors
    return body


class ProblemError(Exception):
    def __init__(self, status: int, code: str, detail: str | None = None, **kwargs: Any) -> None:
        super().__init__(detail or code)
        self.body = problem(status, code, detail, **kwargs)


def _respond(body: dict[str, Any]) -> JSONResponse:
    return JSONResponse(body, status_code=body["status"], media_type="application/problem+json")


def install_handlers(app: FastAPI) -> None:
    @app.exception_handler(ProblemError)
    async def _problem(_: Request, exc: ProblemError) -> JSONResponse:
        return _respond(exc.body)

    @app.exception_handler(ConceptNotFound)
    async def _not_found(_: Request, exc: ConceptNotFound) -> JSONResponse:
        return _respond(problem(404, "not_found", "No such concept."))

    @app.exception_handler(RetrievalError)
    async def _retrieval(_: Request, exc: RetrievalError) -> JSONResponse:
        return _respond(problem(503, "upstream_unavailable", "The curriculum store is not reachable.", retryable=True))

    @app.exception_handler(LLMUnavailable)
    async def _llm(_: Request, exc: LLMUnavailable) -> JSONResponse:
        return _respond(problem(503, "upstream_unavailable", str(exc), retryable=True))

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError) -> JSONResponse:
        # The contract uses 400 where FastAPI defaults to 422, with a JSON Pointer for the field.
        errors = [{"field": "/" + "/".join(str(p) for p in e["loc"][1:]), "message": e["msg"]} for e in exc.errors()]
        return _respond(problem(400, "validation_failed", "Request is invalid.", errors=errors))

    @app.exception_handler(StarletteHTTPException)
    async def _http(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        return _respond(problem(404, "not_found") if exc.status_code in (404, 405) else problem(500, "internal_error"))

    @app.exception_handler(Exception)
    async def _unexpected(_: Request, exc: Exception) -> JSONResponse:
        log.exception("unhandled error", exc_info=exc)
        return _respond(problem(500, "internal_error"))
