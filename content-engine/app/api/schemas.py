from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

TEXT_FORMATS = ("explanation", "notes", "quiz", "slides")
VIDEO_FORMATS = ("animation", "narrated_video")  # additions to the contract's four formats

Format = Literal["explanation", "notes", "quiz", "slides", "animation", "narrated_video"]


class JobRequest(BaseModel):
    """Same fields as contracts LectureMaterialsRequest; `formats` also accepts the two video formats."""

    model_config = ConfigDict(extra="forbid")

    transcript_text: str = Field(min_length=1)
    grade: int = Field(ge=1, le=12)
    subject: str = Field(pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$", max_length=120)
    output_language: Literal["en", "hi", "kn", "te", "ta"]
    formats: list[Format] = Field(min_length=1, max_length=6)

    @model_validator(mode="after")
    def _check(self) -> "JobRequest":
        if not self.transcript_text.strip():
            raise ValueError("transcript_text must not be blank")
        if len(set(self.formats)) != len(self.formats):
            raise ValueError("formats must be unique")
        if self.output_language != "en" and any(f in VIDEO_FORMATS for f in self.formats):
            raise ValueError("animation and narrated_video are English-only for now (output_language must be en)")
        return self
