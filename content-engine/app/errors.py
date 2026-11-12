from __future__ import annotations


class AppError(Exception):
    """Error carried to the client as application/problem+json (contracts/schemas/error.json)."""

    def __init__(
        self,
        status: int,
        code: str,
        title: str,
        detail: str | None = None,
        retryable: bool = False,
        retry_after_seconds: int | None = None,
        errors: list[dict[str, str]] | None = None,
    ) -> None:
        super().__init__(detail or title)
        self.status = status
        self.code = code
        self.title = title
        self.detail = detail
        self.retryable = retryable
        self.retry_after_seconds = retry_after_seconds
        self.errors = errors

    def problem(self) -> dict:
        body: dict = {
            "type": "about:blank",
            "title": self.title,
            "status": self.status,
            "code": self.code,
            "retryable": self.retryable,
        }
        if self.detail:
            body["detail"] = self.detail
        if self.retry_after_seconds:
            body["retry_after_seconds"] = self.retry_after_seconds
        if self.errors:
            body["errors"] = self.errors
        return body
