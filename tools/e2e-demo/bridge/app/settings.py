"""Bridge settings, read from environment variables. Dev defaults run everything on localhost."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_DEMO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    # Upstream services. TRANSCRIPTION_SERVICE_URL is the name docs/BACKEND-API.md uses;
    # CONTENT_ENGINE_URL is the name frontend/ already uses.
    transcription_service_url: str = "http://localhost:8002"
    content_engine_url: str = "http://localhost:8000"

    # Local directory that stands in for the shared /storage volume. It MUST be the same directory
    # the transcription service is started with (its own STORAGE_PATH), because the bridge writes
    # the audio here and sends the service the contract path /storage/lectures/...
    storage_path: Path = _DEMO_ROOT / ".data" / "storage"

    # Fictional teacher id used in the storage path. The demo has no accounts.
    demo_teacher_id: str = "tch_demo"

    poll_interval_seconds: float = 1.5
    # Upload limit from contracts/DECISIONS.md 5.3.
    max_upload_bytes: int = 200 * 1024 * 1024
    # content-engine rejects longer transcripts (its MAX_TRANSCRIPT_CHARS default). Keep in sync.
    max_transcript_chars: int = 100_000
    # How many times to retry a transcription submit that got 503 (service busy / loading).
    submit_retries: int = 20
    # Read timeout for upstream calls. Generous because the engine can be slow under load.
    upstream_timeout_seconds: float = 60.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
