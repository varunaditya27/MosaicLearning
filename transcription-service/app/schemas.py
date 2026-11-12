"""Pydantic models mirroring contracts/openapi/transcription.yaml and contracts/schemas/transcript.json."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Model = Literal["english", "indic"]
Language = Literal["en", "hi", "kn", "te", "ta"]
EngineOverride = Literal["indic-conformer", "indic-whisper", "audiox-south"]
Status = Literal["queued", "processing", "completed", "failed", "cancelled"]
Speaker = Literal["teacher", "student", "background"]
QualityFlag = Literal["good", "fair", "poor"]
Severity = Literal["low", "medium", "high"]

AUDIO_PATH_PATTERN = r"^/storage/lectures/[^/]+/[^/]+\.(mp3|m4a|wav|ogg|flac|webm)$"


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SubmitRequest(Strict):
    lecture_id: str = Field(min_length=1)
    audio_path: str = Field(pattern=AUDIO_PATH_PATTERN)
    model: Model
    language: Language
    engine: EngineOverride | None = None
    speaker_detection: bool = True

    def combination_errors(self) -> list[tuple[str, str]]:
        """Cross-field rules from the spec's allOf. Returned as (JSON Pointer, message)."""
        errs: list[tuple[str, str]] = []
        if self.model == "english":
            if self.language != "en":
                errs.append(("/language", "must be 'en' when model is 'english'"))
            if self.engine is not None:
                errs.append(("/engine", "is only allowed when model is 'indic'"))
        elif self.language == "en":
            errs.append(("/language", "must be one of hi, kn, te, ta when model is 'indic'"))
        return errs


class JobAccepted(Strict):
    job_id: str
    lecture_id: str
    status: Literal["queued"] = "queued"


class Segment(Strict):
    id: int = Field(ge=1)
    text: str
    start_time_ms: int = Field(ge=0)
    end_time_ms: int = Field(ge=0)
    speaker: Speaker | None = None
    confidence: float = Field(ge=0, le=1)


class Transcription(Strict):
    full_text: str
    segments: list[Segment]


class NoisySegment(Strict):
    segment_id: int
    severity: Severity


class Metadata(Strict):
    duration_seconds: float = Field(ge=0)
    model_used: Model
    engine: str | None = None
    language: Language
    speakers_detected: int | None = Field(default=None, ge=0)
    detected_languages: list[str] | None = None
    overall_confidence: float = Field(ge=0, le=1)
    quality_flag: QualityFlag
    noisy_segments: list[NoisySegment] | None = None


class TranscriptionResult(Strict):
    job_id: str
    lecture_id: str
    transcription: Transcription
    metadata: Metadata


class JobStatus(Strict):
    job_id: str
    lecture_id: str
    status: Status
    progress: int = Field(ge=0, le=100)
    message: str | None = None
    error: dict | None = None


def dump(model: BaseModel) -> dict:
    """Serialise without optional fields that are unset (e.g. `speaker` when detection is off)."""
    return model.model_dump(mode="json", exclude_none=True)
