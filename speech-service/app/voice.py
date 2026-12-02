from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Callable
from typing import Protocol

import numpy as np

from app.errors import AppError
from app.text import SPEAKERS, chunks, join, level

log = logging.getLogger(__name__)


class SpeechModel(Protocol):
    rate: int

    def sentence(self, speaker: str, text: str) -> np.ndarray: ...
    def close(self) -> None: ...


class Voice:
    """Speaks one request at a time. The model is loaded on the first request and freed after `idle_seconds` without one,
    because the graphics card is shared with the other services."""

    def __init__(self, loader: Callable[[], SpeechModel], idle_seconds: float) -> None:
        self._loader, self._idle = loader, idle_seconds
        self._model: SpeechModel | None = None
        self._used = time.monotonic()
        self._lock = asyncio.Lock()

    @property
    def loaded(self) -> bool:
        return self._model is not None

    def _speak(self, text: str, language: str) -> tuple[np.ndarray, int]:
        if self._model is None:
            try:
                self._model = self._loader()
            except Exception as exc:  # a gated model without access, no network, no memory
                log.error("could not load the speech model: %s", type(exc).__name__)
                raise AppError(503, "upstream_unavailable", "The speech model could not be loaded", retryable=True) from None
        speaker = SPEAKERS[language]
        pieces = [level(self._model.sentence(speaker, piece)) for piece in chunks(text)]
        if not pieces:
            raise AppError(400, "validation_failed", "Nothing to say")
        return join(pieces, self._model.rate), self._model.rate

    async def speak(self, text: str, language: str) -> tuple[np.ndarray, int]:
        async with self._lock:
            try:
                return await asyncio.to_thread(self._speak, text, language)
            finally:
                self._used = time.monotonic()

    async def free_when_idle(self, check_every: float = 10) -> None:
        while True:
            await asyncio.sleep(check_every)
            async with self._lock:
                if self._model is not None and time.monotonic() - self._used > self._idle:
                    self._model.close()
                    self._model = None
                    log.info("speech model freed after %.0f s idle", self._idle)
