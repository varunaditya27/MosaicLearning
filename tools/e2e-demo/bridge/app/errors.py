"""Problem+json errors, in the shape of contracts/schemas/error.json."""

from __future__ import annotations

from typing import Any


class BridgeError(Exception):
    def __init__(self, status: int, code: str, title: str, detail: str | None = None,
                 retryable: bool = False, retry_after_seconds: int | None = None,
                 errors: list[dict[str, str]] | None = None) -> None:
        super().__init__(detail or title)
        self.status = status
        self.code = code
        self.title = title
        self.detail = detail
        self.retryable = retryable
        self.retry_after_seconds = retry_after_seconds
        self.errors = errors

    def problem(self) -> dict[str, Any]:
        body: dict[str, Any] = {"type": "about:blank", "title": self.title, "status": self.status,
                                "code": self.code, "retryable": self.retryable}
        if self.detail:
            body["detail"] = self.detail
        if self.retry_after_seconds:
            body["retry_after_seconds"] = self.retry_after_seconds
        if self.errors:
            body["errors"] = self.errors
        return body


class UpstreamError(Exception):
    """An upstream service answered with an error. `problem` is its problem+json body (or one we built)."""

    def __init__(self, service: str, status: int, problem: dict[str, Any],
                 retry_after: int | None = None) -> None:
        super().__init__(f"{service} returned {status}")
        self.service = service
        self.status = status
        self.problem = problem
        self.retry_after = retry_after

    @property
    def code(self) -> str:
        return str(self.problem.get("code", "internal_error"))


def validation(detail: str, field: str | None = None) -> BridgeError:
    errors = [{"field": field, "message": detail}] if field else None
    return BridgeError(400, "validation_failed", "Request validation failed", detail, errors=errors)


def not_found(detail: str = "Lecture not found") -> BridgeError:
    return BridgeError(404, "not_found", "Not found", detail)


def conflict(detail: str) -> BridgeError:
    return BridgeError(409, "conflict", "Conflict", detail)


def unavailable(service: str) -> dict[str, Any]:
    return BridgeError(503, "upstream_unavailable", "Upstream service unavailable",
                       f"Could not reach the {service}. Is it running?", retryable=True).problem()
