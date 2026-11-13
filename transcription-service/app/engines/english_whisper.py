"""English engine: faster-whisper on CPU (int8). API checked against faster-whisper 1.2.1."""

from __future__ import annotations

import math
import threading
from pathlib import Path

import numpy as np

from app.config import Settings
from app.engines.base import AsrOutput, ProgressFn, RawSegment, Word
from app.errors import JobCancelled
from app.pipeline.preprocess import read_wav


class EnglishWhisperEngine:
    name = "faster-whisper"

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._model = None

    def load(self) -> None:
        from faster_whisper import WhisperModel

        self._model = WhisperModel(
            self._settings.whisper_model,
            device="cpu",
            compute_type="int8",
            cpu_threads=self._settings.cpu_threads,
        )

    def transcribe(
        self,
        wav_path: Path,
        language: str,
        duration_s: float,
        on_progress: ProgressFn,
        cancel: threading.Event,
    ) -> AsrOutput:
        assert self._model is not None, "load() was not called"
        audio = read_wav(wav_path).astype(np.float32) / 32768.0
        segments, info = self._model.transcribe(
            audio,
            language=language,
            task="transcribe",
            word_timestamps=True,
            vad_filter=True,
            condition_on_previous_text=False,  # Limits repetition loops on long noisy audio.
        )
        total_min = max(1, round(duration_s / 60))
        out: list[RawSegment] = []
        # `segments` is a lazy generator: decoding happens as we iterate, so cancel is checked per segment.
        for seg in segments:
            if cancel.is_set():
                raise JobCancelled()
            raw_words = seg.words or []
            words = [Word(w.word, int(w.start * 1000), int(w.end * 1000)) for w in raw_words]
            # Mean word probability is per segment; avg_logprob is shared when Whisper splits a window.
            if raw_words:
                confidence = sum(w.probability for w in raw_words) / len(raw_words)
            else:
                confidence = math.exp(seg.avg_logprob)
            out.append(
                RawSegment(
                    text=seg.text,
                    start_ms=int(seg.start * 1000),
                    end_ms=int(seg.end * 1000),
                    confidence=min(1.0, max(0.0, confidence)),
                    words=words or None,
                )
            )
            done_min = min(total_min, round(seg.end / 60))
            on_progress(seg.end / duration_s if duration_s else 1.0, f"Transcribing {done_min} of {total_min} min")
        return AsrOutput(out, [info.language] if info.language else [])
