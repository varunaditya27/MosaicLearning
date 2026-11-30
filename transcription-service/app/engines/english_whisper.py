"""English engine: faster-whisper, on the graphics card (int8 weights, half-precision maths) when there is one, else
the CPU (int8). The model is built for each job and released at its end, so the card's memory is held only while a
job runs and the other services and engines can use it in between. API checked against faster-whisper 1.2.1."""

from __future__ import annotations

import math
import threading
from pathlib import Path

import numpy as np

from app.config import Settings
from app.engines.base import AsrOutput, ProgressFn, RawSegment, Word, free_memory
from app.errors import JobCancelled
from app.pipeline.preprocess import read_wav


class EnglishWhisperEngine:
    name = "faster-whisper"

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._path: str | None = None

    def load(self) -> None:
        """Fetch the weights; the model itself goes into memory when a job needs it."""
        from faster_whisper.utils import download_model

        self._path = download_model(self._settings.whisper_model)

    def _open(self):
        import ctranslate2
        from faster_whisper import WhisperModel

        if self._settings.device != "cpu" and ctranslate2.get_cuda_device_count() > 0:
            try:
                return WhisperModel(self._path, device="cuda", compute_type="int8_float16")
            except RuntimeError as exc:  # CTranslate2 reports a full card as a RuntimeError
                if "out of memory" not in str(exc).lower():
                    raise
                free_memory()
        return WhisperModel(self._path, device="cpu", compute_type="int8", cpu_threads=self._settings.cpu_threads)

    def transcribe(
        self,
        wav_path: Path,
        language: str,
        duration_s: float,
        on_progress: ProgressFn,
        cancel: threading.Event,
    ) -> AsrOutput:
        assert self._path is not None, "load() was not called"
        audio = read_wav(wav_path).astype(np.float32) / 32768.0
        model = self._open()
        try:
            return self._run(model, audio, language, duration_s, on_progress, cancel)
        finally:
            del model
            free_memory()

    def _run(self, model, audio, language: str, duration_s: float, on_progress: ProgressFn,
             cancel: threading.Event) -> AsrOutput:
        segments, info = model.transcribe(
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
