"""The ASR engine interface. Every engine (English or Indic) implements ASREngine.

Engines are synchronous: the job runner calls them in a worker thread.
"""

from __future__ import annotations

import ctypes
import gc
import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Protocol


def free_memory() -> None:
    """Hand the memory of a released model back to the system. Python frees the model, but the C allocator keeps the
    pages for the process, so without this a finished job leaves several GB held."""
    gc.collect()
    try:
        ctypes.CDLL("libc.so.6").malloc_trim(0)
    except OSError:  # not glibc (for example macOS in development): nothing to trim
        pass


# on_progress(fraction 0..1 of the audio processed, human-readable message)
ProgressFn = Callable[[float, str], None]


@dataclass
class Word:
    text: str
    start_ms: int
    end_ms: int


@dataclass
class RawSegment:
    text: str
    start_ms: int
    end_ms: int
    confidence: float  # Already normalised to 0..1 by the engine.
    words: list[Word] | None = None  # None when the engine gives no word timestamps.


@dataclass
class AsrOutput:
    segments: list[RawSegment]
    detected_languages: list[str] = field(default_factory=list)


class ASREngine(Protocol):
    name: str  # Reported as metadata.engine, e.g. "faster-whisper".

    def load(self) -> None:
        """Load model weights. Called once, in a background thread."""

    def transcribe(
        self,
        wav_path: Path,
        language: str,
        duration_s: float,
        on_progress: ProgressFn,
        cancel: threading.Event,
    ) -> AsrOutput:
        """Transcribe a 16 kHz mono WAV. Must check `cancel` regularly and raise JobCancelled."""
