"""Produce the materials of one job: text, slides with their PDF, and the explainer video."""
from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from pathlib import Path

from app.api.schemas import TEXT_FORMATS, VIDEO_FORMATS
from app.config import Settings
from app.generate.pipeline import generate_all, material
from app.jobs.export import export_files
from app.jobs.job import Job
from app.llm.base import LLMClient
from app.render.slides import render_slides_pdf
from app.render.video import render_video
from app.render.video.tts import Narrator, RemoteNarrator

log = logging.getLogger(__name__)


async def _slides_pdf(job: Job, texts: dict, folder: Path, stage) -> Path | None:
    await stage("typesetting")
    pdf = folder / "slides.pdf"
    try:
        await asyncio.to_thread(render_slides_pdf, texts["slides"]["body"], job.request.grade, job.request.subject, pdf,
                                job.request.output_language)
    except Exception as exc:  # the slides are still delivered, just without a PDF
        log.warning("job %s: the slides PDF could not be made: %s", job.id, type(exc).__name__)
        return None
    texts["slides"]["body"]["pdf_url"] = f"/api/v1/jobs/{job.id}/files/slides.pdf"
    return pdf


def _video_body(job: Job, plan, video: dict, fmt: str) -> dict:
    return {"title": plan[0].title, "scenes": video["scenes"], "duration_seconds": video["duration_seconds"],
            "video_url": f"/api/v1/jobs/{job.id}/files/{fmt}.mp4", "poster_url": f"/api/v1/jobs/{job.id}/files/poster.jpg"}


async def produce(job: Job, *, settings: Settings, llm: LLMClient, narrator: Narrator | RemoteNarrator, folder: Path,
                  stage: Callable[[str], Awaitable[None]]) -> list[dict]:
    """Generate everything the request asked for and return the materials in the requested order."""
    req = job.request
    text_formats = [f for f in req.formats if f in TEXT_FORMATS]
    want_video = any(f in VIDEO_FORMATS for f in req.formats)
    texts, plan = await generate_all(llm, settings, transcript=req.transcript_text, grade=req.grade, subject=req.subject,
                                     language=req.output_language, text_formats=text_formats, want_plan=want_video, on_stage=stage, revision=req.revision)
    files: dict[str, Path] = {}
    if "slides" in texts and (pdf := await _slides_pdf(job, texts, folder, stage)):
        files["slides"] = pdf
    video = None
    if plan is not None:
        video = await render_video(plan[0], narrator if "narrated_video" in req.formats else None, folder, settings, stage,
                                   plain_animation="animation" in req.formats, language=req.output_language)
        files.update({k: video[k] for k in ("animation", "narrated_video", "poster") if k in video})
    if files:
        await export_files(settings.export_dir, job, files)
    return [texts[fmt] if fmt in TEXT_FORMATS else material(fmt, req.output_language, _video_body(job, plan, video, fmt), plan[1])
            for fmt in req.formats]
