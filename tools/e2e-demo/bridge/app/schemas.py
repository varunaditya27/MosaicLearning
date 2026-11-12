"""Request bodies for the demo's /api/demo routes. Demo-only: these are NOT part of contracts/."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Language = Literal["en", "hi", "kn", "te", "ta"]
Format = Literal["explanation", "notes", "quiz", "slides", "animation", "narrated_video"]
VIDEO_FORMATS = {"animation", "narrated_video"}
AUDIO_EXTENSIONS = {"mp3", "m4a", "wav", "ogg", "flac", "webm"}
INDIC_LANGUAGES = {"hi", "kn", "te", "ta"}
ENGINES = {"indic-conformer", "indic-whisper", "audiox-south"}


class TranscriptEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=400_000)


class GenerateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    grade: int = Field(ge=1, le=12)
    subject: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$", max_length=120)
    output_language: Language
    formats: list[Format] = Field(min_length=1, max_length=6)
