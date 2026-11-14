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

    session_minutes: int = 60
    refresh_days: int = 7
    # The contract asks for Secure cookies. Browsers accept them on localhost over plain http.
    cookie_secure: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()
