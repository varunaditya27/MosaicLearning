"""The AI service, as the backend sees it: curriculum reads and the streamed chat answer (contracts/openapi/ai-service.yaml)."""

from __future__ import annotations

import json
from collections.abc import Iterator
from typing import Any

import httpx

from app.errors import ProblemError

# The AI service sends a heartbeat every 15 s, so a read that waits 45 s means it has stopped (contract).
STREAM_TIMEOUT = httpx.Timeout(10, read=45)


class AiClient:
    def __init__(self, base_url: str, transport: httpx.BaseTransport | None = None, timeout: float = 30) -> None:
        self.http = httpx.Client(base_url=base_url, transport=transport, timeout=timeout)

    def close(self) -> None:
        self.http.close()

    @staticmethod
    def _check(response: httpx.Response) -> None:
        if response.status_code in (400, 404):
            # Its problem bodies use the same codes as ours, so they pass through unchanged.
            body = response.json()
            raise ProblemError(response.status_code, body.get("code", "not_found"), body.get("detail"))
        if response.status_code >= 400:
            raise ProblemError(503, "upstream_unavailable", "The curriculum service is not available.", retryable=True)

    def get(self, path: str, params: dict[str, Any]) -> dict:
        try:
            response = self.http.get(f"/api/v1/curriculum/{path}", params={k: v for k, v in params.items() if v is not None})
        except httpx.HTTPError:
            raise ProblemError(503, "upstream_unavailable", "The curriculum service is not reachable.", retryable=True) from None
        self._check(response)
        return response.json()

    def file(self, path: str) -> bytes:
        """A file the AI service serves, such as a textbook chapter PDF."""
        try:
            response = self.http.get(f"/api/v1/curriculum/{path}", timeout=60)
        except httpx.HTTPError:
            raise ProblemError(503, "upstream_unavailable", "The curriculum service is not reachable.", retryable=True) from None
        self._check(response)
        return response.content

    def answer(self, body: dict) -> Iterator[dict]:
        return self.generate("answer", body)

    def generate(self, kind: str, body: dict) -> Iterator[dict]:
        """The NDJSON events of one /generate/{kind} call, in order. Closing the iterator closes the connection, which
        cancels the work."""
        try:
            with self.http.stream("POST", f"/api/v1/generate/{kind}", json=body, timeout=STREAM_TIMEOUT) as response:
                if response.status_code >= 400:
                    response.read()
                    self._check(response)
                for line in response.iter_lines():
                    if line:
                        yield json.loads(line)
        except httpx.HTTPError:
            raise ProblemError(503, "upstream_unavailable", "The AI service is not reachable.", retryable=True) from None
