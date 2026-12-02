from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SPEECH_", extra="ignore")

    repo: str = "ai4bharat/indic-parler-tts"  # gated on Hugging Face: HF_TOKEN must belong to an account that accepted its terms
    idle_seconds: float = 120  # the model leaves the graphics card after this long without a request


@lru_cache
def get_settings() -> Settings:
    return Settings()
