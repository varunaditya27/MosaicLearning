from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    # Development defaults. They match the db service in docker-compose.yml and are listed in docs/DEV-CREDENTIALS.md.
    # Run on the host (uvicorn), the database is published on 127.0.0.1:5440.
    database_url: str = "postgresql+psycopg://mosaic:mosaic@127.0.0.1:5440/mosaic"
    secret_key: SecretStr = SecretStr("mosaic-development-secret-key-do-not-use-in-production")

    # The content engine: lecture audio and transcripts, finished studio jobs and slide PDFs (contracts/DECISIONS.md P29, P34).
    engine_url: str = "http://127.0.0.1:8000"
    # The AI service: the curriculum, chat answers, and every material made from a concept or a lecture, and every revision.
    ai_service_url: str = "http://127.0.0.1:8001"
    job_poll_seconds: float = 2.0
    job_timeout_seconds: float = 900.0

    # Where slide PDFs are kept for students. In compose this is the backend's own volume (the engine's files are temporary).
    materials_dir: Path = ROOT / "storage" / "materials"

    # A session ends after this long unused, and after session_max_days whatever happens (contracts/DECISIONS.md P31).
    session_idle_hours: int = 48
    session_max_days: int = 14
    # Wrong passwords allowed for one email within the window before sign-in for it pauses.
    login_failures_allowed: int = 10
    login_failure_window_minutes: int = 15
    # The contract asks for Secure cookies. Browsers accept them on localhost over plain http.
    cookie_secure: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()
