"""Thin httpx clients for the two upstream services. Request bodies follow each service's API exactly:
- transcription-service: contracts/openapi/transcription.yaml
- content-engine: content-engine/app/api/schemas.py JobRequest (its own API, not the ai-service contract)
"""

from __future__ import annotations

from typing import Any

import httpx

from .errors import UpstreamError, unavailable


def _retry_after(resp: httpx.Response) -> int | None:
    value = resp.headers.get("Retry-After")
    try:
        return int(value) if value else None
    except ValueError:
        return None


class _Client:
    service = "service"

    def __init__(self, http: httpx.AsyncClient) -> None:
        self.http = http

    async def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        try:
            resp = await self.http.request(method, path, **kwargs)
        except httpx.TransportError as exc:
            raise UpstreamError(self.service, 503, unavailable(self.service)) from exc
        if resp.status_code >= 400:
            try:
                problem = resp.json()
                if not isinstance(problem, dict) or "code" not in problem:
                    raise ValueError
            except ValueError:
                problem = {"type": "about:blank", "title": "Upstream error", "status": resp.status_code,
                           "code": "internal_error", "retryable": resp.status_code >= 500}
            raise UpstreamError(self.service, resp.status_code, problem, _retry_after(resp))
        return resp

    async def healthy(self) -> bool:
        try:
            resp = await self.http.get("/api/v1/health", timeout=3.0)
            return resp.status_code == 200
        except httpx.HTTPError:
            return False


class TranscriptionClient(_Client):
    service = "transcription service"

    async def submit(self, *, lecture_id: str, audio_path: str, model: str, language: str,
                     engine: str | None, speaker_detection: bool = True) -> dict[str, Any]:
        body: dict[str, Any] = {"lecture_id": lecture_id, "audio_path": audio_path, "model": model,
                                "language": language, "speaker_detection": speaker_detection}
        if engine:
            body["engine"] = engine
        return (await self._request("POST", "/api/v1/transcribe", json=body)).json()

    async def status(self, job_id: str) -> dict[str, Any]:
        return (await self._request("GET", f"/api/v1/transcribe/{job_id}")).json()

    async def result(self, job_id: str) -> dict[str, Any]:
        return (await self._request("GET", f"/api/v1/transcribe/{job_id}/result")).json()

    async def delete(self, job_id: str) -> None:
        await self._request("DELETE", f"/api/v1/transcribe/{job_id}")


class EngineClient(_Client):
    service = "content engine"

    async def create_job(self, *, transcript_text: str, grade: int, subject: str,
                         output_language: str, formats: list[str]) -> dict[str, Any]:
        body = {"transcript_text": transcript_text, "grade": grade, "subject": subject,
                "output_language": output_language, "formats": formats}
        return (await self._request("POST", "/api/v1/jobs", json=body)).json()

    async def get_job(self, job_id: str) -> dict[str, Any]:
        return (await self._request("GET", f"/api/v1/jobs/{job_id}")).json()

    async def delete_job(self, job_id: str) -> None:
        await self._request("DELETE", f"/api/v1/jobs/{job_id}")

    async def open_file(self, job_id: str, name: str) -> httpx.Response:
        """Opens a streamed response for a rendered file. The caller must close it."""
        req = self.http.build_request("GET", f"/api/v1/jobs/{job_id}/files/{name}")
        try:
            resp = await self.http.send(req, stream=True)
        except httpx.TransportError as exc:
            raise UpstreamError(self.service, 503, unavailable(self.service)) from exc
        if resp.status_code >= 400:
            await resp.aclose()
            raise UpstreamError(self.service, resp.status_code,
                                {"type": "about:blank", "title": "Not found", "status": 404,
                                 "code": "not_found", "retryable": False})
        return resp
