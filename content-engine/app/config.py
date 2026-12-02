from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    # No default: the app refuses to start unless .env names a provider.
    llm_provider: Literal["gemini", "groq", "mock"]

    gemini_api_key: SecretStr | None = None
    gemini_model: str | None = None
    groq_api_key: SecretStr | None = None
    groq_model: str = "openai/gpt-oss-120b"
    groq_strict_schema: bool = True

    llm_timeout_seconds: float = 90
    # How often one model call is repeated when the provider is busy or its answer breaks the schema. Set LLM_MAX_RETRIES in .env.
    llm_max_retries: int = Field(5, ge=0, le=10)
    llm_max_output_tokens: int = 8192

    max_transcript_chars: int = 100_000
    # Longer transcripts are condensed once into key points, so the many follow-up calls stay small.
    digest_above_chars: int = Field(12_000, ge=1_000)
    llm_concurrency: int = Field(2, ge=1, le=8)
    max_review_attempts: int = Field(3, ge=1, le=5)  # contract caps attempts at 5
    review_pass_score: float = Field(0.6, ge=0, le=1)

    data_dir: Path = ROOT / "data"
    storage_path: Path | None = None
    lecture_dir: Path | None = None
    job_dir: Path | None = None
    transcription_service_url: str = "http://127.0.0.1:8002"
    # Finished videos are copied here and kept until you delete them (jobs themselves expire after job_ttl_hours).
    export_dir: Path = ROOT / "exports"
    kokoro_model_path: Path = ROOT / "models" / "kokoro-v1.0.onnx"
    kokoro_voices_path: Path = ROOT / "models" / "voices-v1.0.bin"
    kokoro_voice: str = "af_heart"
    kokoro_speed: float = 1.0
    # Narration in Hindi, Kannada, Telugu and Tamil comes from the speech service. Unset, those narrated videos are refused.
    speech_service_url: str | None = None

    max_concurrent_jobs: int = 2
    job_ttl_hours: float = 24
    render_timeout_seconds: float = 180  # per scene
    presenter_enabled: bool = True  # draw the mascot into narrated videos

    @field_validator("llm_provider", mode="before")
    @classmethod
    def _lower(cls, v: object) -> object:
        return v.strip().lower() if isinstance(v, str) else v

    @model_validator(mode="after")
    def _provider_is_configured(self) -> "Settings":
        if self.llm_provider == "gemini" and not (self.gemini_api_key and self.gemini_model):
            raise ValueError("LLM_PROVIDER=gemini requires GEMINI_API_KEY and GEMINI_MODEL")
        if self.llm_provider == "groq" and not self.groq_api_key:
            raise ValueError("LLM_PROVIDER=groq requires GROQ_API_KEY")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
