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
    # Indian-language questions are translated to English first (app/retrieval/translate.py). The model is gated:
    # HF_TOKEN must belong to an account that accepted its terms. The revision is the one measured on data/eval.
    translation_model: str = "ai4bharat/indictrans2-indic-en-dist-200M"
    translation_revision: str = "d66a2122ad6d28184f3dc3797b652bd80ae3f65f"
    # Cosine similarity below which a search result does not count as relevant (retrieval-interface.md rule 1).
    # Chosen from data/eval: real questions score above it, off-topic ones below (docs/AI-SERVICE.md).
    concept_threshold: float = 0.55
    passage_threshold: float = 0.6
    # A passage between the floor and passage_threshold still counts when the topic is confirmed: the caller named
    # concepts, or the best concept scores concept_confirms or more (app/retrieval/neo4j_chroma.py).
    passage_floor: float = 0.5
    concept_confirms: float = 0.52

    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-3.5-flash-lite"
    llm_timeout_seconds: float = 60.0
    llm_max_retries: int = 3

    # "fixture" serves the invented one-chapter example data, so the service runs without Neo4j, ChromaDB or the model.
    retriever: str = "neo4j_chroma"
    # The textbook chapter PDFs ingestion read (data/raw, mounted at /data in compose), served for the PDF viewer.
    raw_dir: Path = Path("/data/raw")


@lru_cache
def get_settings() -> Settings:
    return Settings()
