from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    # Internal compose addresses. Run on the host, point them at published ports instead.
    neo4j_url: str = "bolt://neo4j:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: SecretStr = SecretStr("mosaic-dev-password")
    chroma_host: str = "chroma"
    chroma_port: int = 8000

    embedding_model: str = "Qwen/Qwen3-Embedding-0.6B"
    # Cosine similarity below which a search result does not count as relevant (retrieval-interface.md rule 1).
    # Measured on data/eval; see docs/AI-SERVICE.md.
    concept_threshold: float = 0.45
    passage_threshold: float = 0.45

    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    llm_timeout_seconds: float = 60.0
    llm_max_retries: int = 3

    # "fixture" serves the invented one-chapter example data, so the service runs without Neo4j, ChromaDB or the model.
    retriever: str = "neo4j_chroma"


@lru_cache
def get_settings() -> Settings:
    return Settings()
