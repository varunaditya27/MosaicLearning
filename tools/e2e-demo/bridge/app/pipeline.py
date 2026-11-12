"""Background work: submit and follow a transcription job, then follow a generation job.

Nothing here logs transcript text or audio paths (AGENTS.md 3.5).
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

from .clients import EngineClient, TranscriptionClient
from .errors import UpstreamError
from .settings import Settings
from .store import Lecture

log = logging.getLogger("bridge")

_TERMINAL_ENGINE = {"completed", "failed", "cancelled"}


def _fail_problem(code: str, title: str, detail: str, retryable: bool = False) -> dict[str, Any]:
    return {"type": "about:blank", "title": title, "status": 502, "code": code,
            "retryable": retryable, "detail": detail}


async def run_transcription(lecture: Lecture, client: TranscriptionClient, settings: Settings) -> None:
    """Submit (retrying while the service says 503) and poll until the transcript arrives."""
    try:
        job = None
        for _ in range(settings.submit_retries + 1):
            try:
                job = await client.submit(lecture_id=lecture.id, audio_path=lecture.audio_contract_path,
                                          model=lecture.model, language=lecture.language,
                                          engine=lecture.engine)
                break
            except UpstreamError as exc:
                if exc.status != 503:
                    raise
                lecture.message = "Transcription service is busy or loading models; retrying"
                await asyncio.sleep(exc.retry_after or 10)
        if job is None:
            raise UpstreamError(client.service, 503, _fail_problem(
                "upstream_unavailable", "Upstream service unavailable",
                "The transcription service stayed unavailable.", retryable=True))

        lecture.transcription_job_id = job["job_id"]
        lecture.transcription_status = "queued"
        lecture.message = None
        while True:
            await asyncio.sleep(settings.poll_interval_seconds)
            status = await client.status(job["job_id"])
            lecture.transcription_status = status["status"] if status["status"] != "cancelled" else "failed"
            lecture.progress = int(status.get("progress") or 0)
            lecture.message = status.get("message")
            if status["status"] == "completed":
                lecture.transcript = await client.result(job["job_id"])
                lecture.progress = 100
                lecture.message = None
                log.info("lecture %s transcribed", lecture.id)
                return
            if status["status"] in ("failed", "cancelled"):
                lecture.error = status.get("error") or _fail_problem(
                    "transcription_failed", "Transcription failed", "The transcription job did not finish.")
                log.info("lecture %s transcription %s", lecture.id, status["status"])
                return
    except asyncio.CancelledError:
        raise
    except UpstreamError as exc:
        lecture.transcription_status = "failed"
        lecture.error = exc.problem
        log.info("lecture %s transcription error code=%s", lecture.id, exc.code)
    except Exception:  # noqa: BLE001 - keep the demo alive; report a generic error to the UI
        lecture.transcription_status = "failed"
        lecture.error = _fail_problem("internal_error", "Internal error", "The bridge hit an unexpected error.")
        log.exception("lecture %s transcription crashed", lecture.id)


def rewrite_file_urls(materials: list[dict[str, Any]], lecture_id: str, job_id: str) -> list[dict[str, Any]]:
    """content-engine returns /api/v1/jobs/{job}/files/{name}; point those at the bridge instead."""
    prefix = f"/api/v1/jobs/{job_id}/files/"
    target = f"/api/demo/lectures/{lecture_id}/files/"
    for m in materials:
        body = m.get("body") or {}
        for key in ("pdf_url", "video_url", "poster_url"):
            value = body.get(key)
            if isinstance(value, str) and value.startswith(prefix):
                body[key] = target + value[len(prefix):]
    return materials


async def run_generation(lecture: Lecture, client: EngineClient, settings: Settings) -> None:
    gen = lecture.generation
    assert gen is not None and gen.job_id is not None
    try:
        while True:
            await asyncio.sleep(settings.poll_interval_seconds)
            job = await client.get_job(gen.job_id)
            gen.status = job["status"]
            gen.stage = job.get("stage")
            if job["status"] in _TERMINAL_ENGINE:
                gen.finished_at = datetime.now(timezone.utc)
                if job["status"] == "completed":
                    materials = (job.get("result") or {}).get("materials") or []
                    gen.materials = rewrite_file_urls(materials, lecture.id, gen.job_id)
                else:
                    gen.error = job.get("error")
                log.info("lecture %s generation %s", lecture.id, job["status"])
                return
    except asyncio.CancelledError:
        raise
    except UpstreamError as exc:
        gen.status = "failed"
        gen.error = exc.problem
        gen.finished_at = datetime.now(timezone.utc)
        log.info("lecture %s generation error code=%s", lecture.id, exc.code)
    except Exception:  # noqa: BLE001
        gen.status = "failed"
        gen.error = _fail_problem("internal_error", "Internal error", "The bridge hit an unexpected error.")
        gen.finished_at = datetime.now(timezone.utc)
        log.exception("lecture %s generation crashed", lecture.id)
