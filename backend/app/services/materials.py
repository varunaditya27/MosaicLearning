from __future__ import annotations

import logging
import os
import re
from pathlib import Path

from app.clients.engine import EngineClient
from app.config import Settings
from app.errors import ProblemError

log = logging.getLogger(__name__)

TEXT_FORMATS = ("explanation", "notes", "quiz", "slides")


ENGINE_PDF = re.compile(r"^/api/v1/jobs/[0-9a-f]+/files/slides\.pdf$")
MAX_PDF_BYTES = 20 * 1024 * 1024


def pdf_path(settings: Settings, version_id: str) -> Path:
    return settings.materials_dir / "slides" / f"{version_id}.pdf"


def keep_pdf(material: dict, content_id: str, version_id: str, engine: EngineClient, settings: Settings,
             grade: int, subject: str) -> dict:
    """Every deck gets a PDF in our own storage. Studio decks come with a link to the content engine's temporary file,
    which students cannot reach, so the file is copied; decks from the AI service have none, so the engine draws one.
    If that fails the link is dropped and the deck still works."""
    if material["format"] != "slides":
        return material
    body = material["body"]
    link = body.pop("pdf_url", None)
    if link and not ENGINE_PDF.match(link):
        return material
    try:
        data = engine.get_file(link) if link else engine.render_slides(body, grade, subject, material["output_language"])
        if not data.startswith(b"%PDF") or len(data) > MAX_PDF_BYTES:
            raise ValueError("not a PDF, or too large")
        path = pdf_path(settings, version_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        temp = path.with_suffix(".tmp")
        temp.write_bytes(data)
        os.replace(temp, path)  # a reader never sees a half-written file
    except (ProblemError, ValueError, OSError):
        log.warning("slides PDF for %s was not kept", version_id)
        return material
    body["pdf_url"] = f"/api/v1/content/{content_id}/pdf"
    return material


def title_of(material: dict) -> str | None:
    body = material["body"]
    return body.get("deck_title") or body.get("title")
