"""The generation service, as the backend sees it. Today that is the content engine (contracts/DECISIONS.md P21)."""

from __future__ import annotations

from typing import Any

import httpx

from app.errors import ProblemError


class EngineClient:
    def __init__(self, base_url: str, transport: httpx.BaseTransport | None = None, timeout: float = 30) -> None:
        self.http = httpx.Client(base_url=base_url, transport=transport, timeout=timeout)

    def close(self) -> None:
        self.http.close()

    def _send(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        try:
            response = self.http.request(method, path, **kwargs)
        except httpx.HTTPError:
            raise ProblemError(503, "upstream_unavailable", "The generation service is not reachable.", retryable=True) from None
        if response.status_code == 404:
            raise ProblemError(404, "not_found", "The generation service has no such job.")
        if response.status_code >= 500:
            raise ProblemError(503, "upstream_unavailable", "The generation service failed.", retryable=True)
        if response.status_code >= 400:
            raise ProblemError(500, "internal_error", "The generation service rejected the request.")
        return response

    def _call(self, method: str, path: str, **kwargs: Any) -> dict:
        return self._send(method, path, **kwargs).json()

    def get_file(self, path: str) -> bytes:
        return self._send("GET", path).content

    def get_job(self, job_id: str) -> dict:
        return self._call("GET", f"/api/v1/jobs/{job_id}")

    def start_revision(self, source: dict, fmt: str, previous_body: dict, feedback: str) -> str:
        job = self._call("POST", "/api/v1/jobs", json={
            "transcript_text": source["transcript_text"], "grade": source["grade"], "subject": source["subject"],
            "output_language": source["output_language"], "formats": [fmt],
            "revision": {"previous_body": previous_body, "feedback": feedback},
        })
        return job["job_id"]
