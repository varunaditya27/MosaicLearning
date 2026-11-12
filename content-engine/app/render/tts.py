from __future__ import annotations

import asyncio
import re
from pathlib import Path

import soundfile as sf

from app.errors import AppError


class Narrator:
    """Kokoro text-to-speech (English), loaded on first use. The ONNX session is not shared across threads."""

    def __init__(self, model_path: Path, voices_path: Path, voice: str, speed: float) -> None:
        self.model_path, self.voices_path, self.voice, self.speed = model_path, voices_path, voice, speed
        self._kokoro = None
        self._lock = asyncio.Lock()

    def missing_files(self) -> list[str]:
        return [str(p) for p in (self.model_path, self.voices_path) if not p.is_file()]

    def _load(self):
        if self._kokoro is None:
            from kokoro_onnx import Kokoro
            self._kokoro = Kokoro(str(self.model_path), str(self.voices_path))
            if self.voice not in self._kokoro.get_voices():
                raise AppError(500, "internal_error", "Unknown narrator voice",
                               f"KOKORO_VOICE={self.voice} is not in the voices file.")
        return self._kokoro

    def _synthesize(self, text: str, out: Path) -> float:
        samples, rate = self._load().create(text, voice=self.voice, speed=self.speed, lang="en-us")
        sf.write(out, samples, rate)
        return len(samples) / rate

    async def synthesize(self, text: str, out: Path) -> float:
        """Write a WAV file and return its length in seconds."""
        text = re.sub(r"\s+", " ", "".join(c for c in text if c.isprintable())).strip()
        if not text:
            raise AppError(502, "generation_failed", "Empty narration")
        if self.missing_files():
            raise AppError(503, "upstream_unavailable", "Kokoro model files are missing",
                           "Download kokoro-v1.0.onnx and voices-v1.0.bin into models/ (see README).")
        async with self._lock:
            return await asyncio.to_thread(self._synthesize, text, out)
