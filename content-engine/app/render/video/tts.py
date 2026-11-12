from __future__ import annotations

import asyncio
import os
import re
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import soundfile as sf

from app.errors import AppError


@dataclass(frozen=True)
class Speech:
    seconds: float
    starts: list[float]  # when each spoken word begins, in seconds; empty if the model reports no timings


def word_starts(timings) -> list[float]:
    """Kokoro reports one entry per phoneme and a space entry between words; pauses and punctuation hold no letters."""
    starts: list[float] = []
    begin, spoken = None, False
    for t in timings:
        if t.phoneme == " ":
            if spoken:
                starts.append(begin)
            begin, spoken = None, False
            continue
        if begin is None:
            begin = t.start
        spoken = spoken or t.phoneme.isalpha()
    if spoken:
        starts.append(begin)
    return starts


class Narrator:
    """Kokoro text-to-speech (English), loaded on first use. The ONNX session is not shared across threads."""

    def __init__(self, model_path: Path, voices_path: Path, voice: str, speed: float) -> None:
        self.model_path, self.voices_path, self.voice, self.speed = model_path, voices_path, voice, speed
        self._kokoro = None
        self._lock = asyncio.Lock()

    def missing_files(self) -> list[str]:
        """Model files that are absent or unreadable by this process (for example a mount without permission)."""
        def usable(p: Path) -> bool:
            try:
                return p.is_file() and os.access(p, os.R_OK)
            except OSError:
                return False
        return [str(p) for p in (self.model_path, self.voices_path) if not usable(p)]

    def _load(self):
        if self._kokoro is None:
            from kokoro_onnx import Kokoro
            self._kokoro = Kokoro(str(self.model_path), str(self.voices_path))
            if self.voice not in self._kokoro.get_voices():
                raise AppError(500, "internal_error", "Unknown narrator voice",
                               f"KOKORO_VOICE={self.voice} is not in the voices file.")
        return self._kokoro

    def _synthesize(self, text: str, out: Path) -> Speech:
        samples, rate, timings = self._load().create_timed(text, voice=self.voice, speed=self.speed, lang="en-us")
        if len(samples) == 0 or float(np.max(np.abs(samples))) < 1e-3:
            raise AppError(502, "generation_failed", "Narration came out silent", retryable=True)
        sf.write(out, samples, rate)
        return Speech(len(samples) / rate, word_starts(timings))

    async def synthesize(self, text: str, out: Path) -> Speech:
        """Write a WAV file and return its length in seconds and when each word starts."""
        text = re.sub(r"\s+", " ", "".join(c for c in text if c.isprintable())).strip()
        if not text:
            raise AppError(502, "generation_failed", "Empty narration")
        if self.missing_files():
            raise AppError(503, "upstream_unavailable", "Kokoro model files are missing",
                           "Download kokoro-v1.0.onnx and voices-v1.0.bin into models/ (see README).")
        async with self._lock:
            return await asyncio.to_thread(self._synthesize, text, out)
