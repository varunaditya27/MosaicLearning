"""The generation service, as the backend sees it. Today that is the content engine (contracts/DECISIONS.md P21)."""

from __future__ import annotations

import copy
from typing import Any

import httpx

from app.errors import ProblemError


class EngineClient:
    def __init__(self, base_url: str, transport: httpx.BaseTransport | None = None, timeout: float = 30) -> None:
        self.http = httpx.Client(base_url=base_url, transport=transport, timeout=timeout)
        self.teacher_id: str | None = None

    def as_teacher(self, teacher_id: str) -> EngineClient:
        """The same connection acting for one teacher: the engine shows each teacher only their own jobs and lectures."""
        scoped = copy.copy(self)
        scoped.teacher_id = teacher_id
        return scoped

    def close(self) -> None:
        self.http.close()

    def _send(self, method: str, path: str, passthrough: bool = False, **kwargs: Any) -> httpx.Response:
        if self.teacher_id:
            kwargs["headers"] = {**kwargs.get("headers", {}), "X-Mosaic-Teacher": self.teacher_id}
        try:
            response = self.http.request(method, path, **kwargs)
        except httpx.HTTPError:
            raise ProblemError(503, "upstream_unavailable", "The generation service is not reachable.", retryable=True) from None
        if passthrough and response.status_code in (400, 409, 413, 415):
            # The person's own mistake (a wrong file, a transcript that is not ready): its problem body says what to fix.
            body = response.json()
            raise ProblemError(response.status_code, body.get("code", "validation_failed"), body.get("detail") or body.get("title"))
        if response.status_code == 404:
            raise ProblemError(404, "not_found", "The generation service has no such job.")
        if response.status_code >= 500:
            raise ProblemError(503, "upstream_unavailable", "The generation service failed.", retryable=True)
        if response.status_code >= 400:
            raise ProblemError(500, "internal_error", "The generation service rejected the request.")
        return response

    def _call(self, method: str, path: str, **kwargs: Any) -> dict:
        return self._send(method, path, **kwargs).json()

    # Lectures: the engine keeps the audio and transcripts and talks to the transcription service.
    def lectures(self) -> list[dict]:
        return self._call("GET", "/api/v1/lectures")["items"]

    def lecture(self, lecture_id: str) -> dict:
        return self._call("GET", f"/api/v1/lectures/{lecture_id}")

    def upload_lecture(self, audio: Any, filename: str, content_type: str, form: dict) -> dict:
        files = {"audio": (filename, audio, content_type or "application/octet-stream")}
        return self._send("POST", "/api/v1/lectures", passthrough=True, files=files, data=form, timeout=300).json()

    def transcript(self, lecture_id: str) -> dict:
        return self._send("GET", f"/api/v1/lectures/{lecture_id}/transcript", passthrough=True).json()

    def save_transcript(self, lecture_id: str, text: str) -> dict:
        return self._send("PUT", f"/api/v1/lectures/{lecture_id}/transcript", passthrough=True, json={"text": text}).json()

    def delete_lecture(self, lecture_id: str) -> None:
        self._send("DELETE", f"/api/v1/lectures/{lecture_id}")

    def start_job(self, request: dict) -> str:
        return self._send("POST", "/api/v1/jobs", passthrough=True, json=request).json()["job_id"]

    def get_file(self, path: str) -> bytes:
        return self._send("GET", path).content

    def get_job(self, job_id: str) -> dict:
        return self._call("GET", f"/api/v1/jobs/{job_id}")

    def render_slides(self, body: dict, grade: int, subject: str, language: str) -> bytes:
        """A slides body as the studio's 16:9 PDF, for decks written by the AI service."""
        return self._send("POST", "/api/v1/render/slides-pdf", timeout=120,
                          json={"body": body, "grade": grade, "subject": subject, "language": language}).content
