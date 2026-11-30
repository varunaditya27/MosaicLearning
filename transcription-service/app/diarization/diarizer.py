"""Speaker diarization with pyannote.audio, on the graphics card for the length of a job when there is one, else on the
CPU. API checked against pyannote.audio 4.0.7.

Returns anonymous turns only (SPEAKER_00, SPEAKER_01, ...). Uses the pipeline's
`exclusive_speaker_diarization`, which has no overlapping turns and is meant for aligning with ASR.
"""

from __future__ import annotations

import threading
from pathlib import Path

import numpy as np

from app.config import Settings
from app.errors import JobCancelled
from app.pipeline.align import Turn
from app.pipeline.preprocess import SAMPLE_RATE, read_wav


class PyannoteDiarizer:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._pipeline = None

    def load(self) -> None:
        from pyannote.audio import Pipeline

        token = self._settings.hf_token.get_secret_value() if self._settings.hf_token else None
        pipeline = Pipeline.from_pretrained(self._settings.diarization_model, token=token)
        if pipeline is None:
            raise RuntimeError("diarization pipeline could not be loaded (gated model or missing HF_TOKEN?)")
        self._pipeline = pipeline

    def diarize(self, wav_path: Path, cancel: threading.Event) -> list[Turn]:
        import torch

        assert self._pipeline is not None, "load() was not called"
        # Pass the waveform in memory, so pyannote does not decode the file a second time.
        samples = read_wav(wav_path).astype(np.float32) / 32768.0
        waveform = torch.from_numpy(samples).unsqueeze(0)

        def hook(*_args, **_kwargs) -> None:
            if cancel.is_set():
                raise JobCancelled()

        on_card = False
        if self._settings.device != "cpu" and torch.cuda.is_available():
            try:
                self._pipeline.to(torch.device("cuda"))
                on_card = True
            except torch.OutOfMemoryError:
                self._pipeline.to(torch.device("cpu"))  # a full card means the processor, not a failed job
        try:
            output = self._pipeline({"waveform": waveform, "sample_rate": SAMPLE_RATE}, hook=hook)
        finally:
            if on_card:
                self._pipeline.to(torch.device("cpu"))
                torch.cuda.empty_cache()
        annotation = getattr(output, "exclusive_speaker_diarization", output)
        return [
            Turn(int(seg.start * 1000), int(seg.end * 1000), str(label))
            for seg, _, label in annotation.itertracks(yield_label=True)
        ]
