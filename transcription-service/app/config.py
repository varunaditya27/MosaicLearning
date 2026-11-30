"""The single settings module. Values come from environment variables (see docs/TRANSCRIPTION-SERVICE.md)."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

IndicEngineName = Literal["indic-conformer", "indic-whisper", "audiox-south"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(extra="ignore")

    # Where the shared volume is mounted. Request paths always start with /storage (contract);
    # locally the volume may live elsewhere, so /storage/... is mapped onto this directory.
    storage_path: Path = Path("/storage")
    # Container-local directory for job snapshots and results (never the shared volume).
    job_dir: Path = Path("/var/lib/transcription/jobs")

    # Secrets: read from the environment only, never logged.
    hf_token: SecretStr | None = None

    # ASR
    # "auto" uses the graphics card for English Whisper and speaker labels when there is one; "cpu" never does.
    device: Literal["auto", "cpu"] = "auto"
    cpu_threads: int = 0  # 0 lets the library decide.
    whisper_model: str = "large-v3"  # Default size is decided by the benchmark.
    indic_engine: IndicEngineName = "indic-conformer"  # Default is decided by the benchmark.
    # Default pipeline of pyannote.audio 4.x (gated on Hugging Face: accept its terms, set HF_TOKEN).
    diarization_model: str = "pyannote/speaker-diarization-community-1"
    # IndicConformer: folder holding the model's files. Downloaded there on first load if missing (needs
    # HF_TOKEN and the model's terms accepted). Must hold real files, not Hugging Face cache symlinks.
    indic_conformer_dir: Path = Path("/var/lib/transcription/models/indic-conformer-600m-multilingual")
    # Longest chunk fed to IndicConformer. Longer chunks lose words (spike: 3.0% CER at 10 s, 29.5% at 30 s).
    indic_chunk_max_seconds: float = 10.0
    # IndicWhisper: one folder per language code, each unpacked from AI4Bharat's release zip on first use.
    indic_whisper_dir: Path = Path("/var/lib/transcription/models/indic-whisper")
    # AudioX-South: downloaded on first load (gated: needs HF_TOKEN with the model's terms accepted).
    audiox_dir: Path = Path("/var/lib/transcription/models/audiox-south-v1")
    # Comma-separated models to load at startup: faster-whisper, pyannote, or engine names.
    preload: str = "faster-whisper,pyannote"

    # Jobs (contract: one active job per lecture, results kept 24 h, max 90 minutes of audio)
    result_ttl_hours: int = 24
    max_queue: int = 10
    max_duration_seconds: int = 90 * 60
    retry_after_seconds: int = 30
    sweep_interval_seconds: int = 600

    # Speaker alignment (app/pipeline/align.py). Starting values from one test clip; tune on benchmark data.
    align_min_run_words: int = 3
    align_min_run_ms: int = 1000
    align_pause_ms: int = 700
    align_max_sentence_words: int = 30

    # Role labeller. The defaults reproduce the documented heuristic (most speaking time = teacher) and
    # turn the other features off. Change them only from measured benchmark results.
    role_weight_share: float = 1.0
    role_weight_turn_length: float = 0.0
    role_weight_loudness: float = 0.0
    role_weight_confidence: float = 0.0
    background_max_share: float = 0.0  # 0 disables the background label.
    background_max_rel_loudness: float = 0.0
    background_max_confidence: float = 0.0

    # Noisy-segment severities by segment confidence. Untuned starting points; tune on benchmark data.
    noisy_low_below: float = 0.70
    noisy_medium_below: float = 0.55
    noisy_high_below: float = 0.40

    @property
    def preload_names(self) -> list[str]:
        return [p.strip() for p in self.preload.split(",") if p.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
