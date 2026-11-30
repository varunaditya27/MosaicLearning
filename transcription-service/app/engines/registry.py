"""Picks the engine for a request and tracks which models are loaded.

Models load in background threads. Until a model is ready, a submit that needs it gets
503 `upstream_unavailable` (the contract's "ASR models are not loaded").
"""

from __future__ import annotations

import logging
import threading
from typing import Any, Callable, Literal

from app.config import Settings

log = logging.getLogger(__name__)

State = Literal["unloaded", "loading", "ready", "failed"]

ENGLISH_ENGINE = "faster-whisper"
DIARIZER = "pyannote"


def engine_name_for(model: str, override: str | None, settings: Settings) -> str:
    if model == "english":
        return ENGLISH_ENGINE
    return override or settings.indic_engine


def default_factories(settings: Settings) -> dict[str, Callable[[], Any]]:
    """Real model factories. Imported lazily so tests never import the ML libraries."""

    def whisper() -> Any:
        from app.engines.english_whisper import EnglishWhisperEngine

        return EnglishWhisperEngine(settings)

    def pyannote() -> Any:
        from app.diarization.diarizer import PyannoteDiarizer

        return PyannoteDiarizer(settings)

    def indic_conformer() -> Any:
        from app.engines.indic_conformer import IndicConformerEngine

        return IndicConformerEngine(settings)

    def indic_whisper() -> Any:
        from app.engines.hf_whisper import IndicWhisperEngine

        return IndicWhisperEngine(settings)

    def audiox_south() -> Any:
        from app.engines.hf_whisper import AudioXSouthEngine

        return AudioXSouthEngine(settings)

    return {ENGLISH_ENGINE: whisper, DIARIZER: pyannote, "indic-conformer": indic_conformer,
            "indic-whisper": indic_whisper, "audiox-south": audiox_south}


class ModelRegistry:
    def __init__(self, factories: dict[str, Callable[[], Any]]) -> None:
        self._factories = factories
        self._state: dict[str, State] = {}
        self._objects: dict[str, Any] = {}
        self._lock = threading.Lock()

    def state(self, name: str) -> State:
        with self._lock:
            return self._state.get(name, "unloaded")

    def ensure_loading(self, name: str) -> State:
        """Return the current state and start loading if nothing has been tried yet."""
        with self._lock:
            state = self._state.get(name, "unloaded")
            if state != "unloaded":
                return state
            if name not in self._factories:
                self._state[name] = "failed"
                return "failed"
            self._state[name] = "loading"
        threading.Thread(target=self._load, args=(name,), name=f"load-{name}", daemon=True).start()
        return "loading"

    def _load(self, name: str) -> None:
        try:
            obj = self._factories[name]()
            obj.load()
        except Exception as exc:  # noqa: BLE001 - any load failure leaves the model unavailable
            log.error("model %s failed to load: %s", name, type(exc).__name__)
            with self._lock:
                self._state[name] = "failed"
            return
        with self._lock:
            self._objects[name] = obj
            self._state[name] = "ready"
        log.info("model %s ready", name)

    def get(self, name: str) -> Any:
        with self._lock:
            return self._objects[name]
