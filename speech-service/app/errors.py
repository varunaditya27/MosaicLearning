from __future__ import annotations


class AppError(Exception):
    """Carried to the client as application/problem+json, in the same shape as the other services."""

    def __init__(self, status: int, code: str, title: str, detail: str | None = None, retryable: bool = False) -> None:
        super().__init__(detail or title)
        self.status, self.code, self.title, self.detail, self.retryable = status, code, title, detail, retryable

    def problem(self) -> dict:
        body = {"type": "about:blank", "title": self.title, "status": self.status, "code": self.code, "retryable": self.retryable}
        if self.detail:
            body["detail"] = self.detail
        return body
