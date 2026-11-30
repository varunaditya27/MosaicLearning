"""Indic engines built on fine-tuned Whisper checkpoints, run with Hugging Face transformers.

- IndicWhisper (AI4Bharat, MIT): one Whisper-medium fine-tune per language, from the Vistaar release
  (https://github.com/AI4Bharat/vistaar). Each language's zip is downloaded and unpacked the first time that language
  is used, and only one language is kept in memory at a time. Their generation settings predate Whisper's language
  table, which is copied from openai/whisper-medium.
- AudioX-South (Jivi AI, Apache-2.0, gated on Hugging Face): one Whisper-large fine-tune for Tamil, Telugu, Kannada
  and Malayalam (https://huggingface.co/jiviai/audioX-south-v1). It does not cover Hindi.

Audio is cut at speech pauses into pieces that fit Whisper's 30 s window, as for IndicConformer. A segment's
confidence is the geometric mean of its tokens' probabilities. These checkpoints give no word timestamps, so segments
carry none. The graphics card is used in half precision when there is one; otherwise the CPU, in full precision.
"""

from __future__ import annotations

import gc
import logging
import re
import shutil
import sys
import threading
import urllib.request
import zipfile
from contextlib import contextmanager
from pathlib import Path
from typing import Callable, Iterator

import numpy as np

from app.config import Settings
from app.engines.base import AsrOutput, ProgressFn, RawSegment, free_memory
from app.engines.indic_conformer import SAMPLE_RATE, RegionsFn, group_regions, vad_regions
from app.errors import JobCancelled, TranscriptionFailed
from app.pipeline.preprocess import read_wav

log = logging.getLogger(__name__)

CHUNK_SECONDS = 28.0  # under Whisper's 30 s window, leaving room for the speech padding
LANGUAGE_NAMES = {"hi": "Hindi", "kn": "Kannada", "te": "Telugu", "ta": "Tamil"}
# Whisper's control tokens. Older checkpoints do not mark them as special, so decoding can leave them in the text.
CONTROL_TOKEN = re.compile(r"<\|[^|>]*\|>")

INDIC_WHISPER_ZIPS = {
    "hi": "https://indicwhisper.objectstore.e2enetworks.net/hindi_models.zip",
    "kn": "https://indicwhisper.objectstore.e2enetworks.net/kannada_models.zip",
    "te": "https://indicwhisper.objectstore.e2enetworks.net/telugu_models.zip",
    "ta": "https://indicwhisper.objectstore.e2enetworks.net/tamil_models.zip",
}
AUDIOX_REPO = "jiviai/audioX-south-v1"
AUDIOX_REVISION = "7545e3b9c55cff66b5a6f9a4fccb7e429c4405df"
AUDIOX_LANGUAGES = ("kn", "te", "ta")


@contextmanager
def card_full() -> Iterator[None]:
    """A full graphics card is a condition to retry, not a crash. The half-loaded model is dropped first, so the memory
    is free again for the next try. Matched by class name so this module does not import torch."""
    try:
        yield
    except Exception as exc:
        if type(exc).__name__ != "OutOfMemoryError":
            raise
    else:
        return
    gc.collect()
    torch = sys.modules.get("torch")
    if torch is not None and torch.cuda.is_available():
        torch.cuda.empty_cache()
    raise TranscriptionFailed("The graphics card is full. Close other programs that use it, then try again.",
                              retryable=True) from None


class WhisperCheckpoint:
    """One checkpoint folder in memory: 16 kHz audio of up to 30 s -> (text, confidence)."""

    def __init__(self, model_dir: Path, base: str = "openai/whisper-medium") -> None:
        import torch
        from transformers import GenerationConfig, WhisperForConditionalGeneration, WhisperProcessor

        self._torch = torch
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self._dtype = torch.float16 if self.device == "cuda" else torch.float32
        self._processor = WhisperProcessor.from_pretrained(model_dir)
        self._model = WhisperForConditionalGeneration.from_pretrained(model_dir, dtype=self._dtype).to(self.device).eval()
        config = self._model.generation_config
        if not hasattr(config, "lang_to_id"):
            # Older checkpoints (IndicWhisper) predate the language table in generation_config. It is the same table as
            # in the Whisper model they were fine-tuned from, so it is taken from there.
            source = GenerationConfig.from_pretrained(base)
            for key in ("lang_to_id", "task_to_id", "is_multilingual", "no_timestamps_token_id"):
                setattr(config, key, getattr(source, key))

    def transcribe(self, audio: np.ndarray, language: str) -> tuple[str, float]:
        torch = self._torch
        features = self._processor(audio, sampling_rate=SAMPLE_RATE, return_tensors="pt").input_features
        features = features.to(self.device, dtype=self._dtype)
        with torch.inference_mode():
            # The output length is bounded by the checkpoint's own max_length (448 tokens, Whisper's decoder size).
            out = self._model.generate(features, language=language, task="transcribe", return_dict_in_generate=True,
                                       output_scores=True)
            scores = self._model.compute_transition_scores(out.sequences, out.scores, normalize_logits=True)
        text = self._processor.batch_decode(out.sequences, skip_special_tokens=True, clean_up_tokenization_spaces=False)[0]
        text = CONTROL_TOKEN.sub("", text).strip()
        logprobs = scores[0].float().cpu().numpy()
        logprobs = logprobs[np.isfinite(logprobs)]
        confidence = float(np.exp(logprobs.mean())) if logprobs.size else 0.0
        return text, min(1.0, max(0.0, confidence))

    def close(self) -> None:
        del self._model
        if self.device == "cuda":
            self._torch.cuda.empty_cache()


class Resident:
    """The one Whisper checkpoint kept in memory for both engines. AudioX-South (about 3 GB in half precision) and an
    IndicWhisper language (about 1.5 GB) do not both fit beside the AI service on an 8 GB graphics card, so loading one
    releases the other, and a job releases it when it ends so the card is free for the next engine."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._held: tuple[str, WhisperCheckpoint] | None = None

    def get(self, key: str, load: Callable[[], WhisperCheckpoint]) -> WhisperCheckpoint:
        with self._lock:
            if self._held and self._held[0] == key:
                return self._held[1]
            if self._held:
                self._held[1].close()
                self._held = None
            with card_full():
                self._held = (key, load())
            return self._held[1]

    def release(self) -> None:
        with self._lock:
            if self._held:
                self._held[1].close()
                self._held = None
        free_memory()


RESIDENT = Resident()


def transcribe_chunks(model: WhisperCheckpoint, audio: np.ndarray, language: str, duration_s: float,
                      regions: RegionsFn, on_progress: ProgressFn, cancel: threading.Event) -> list[RawSegment]:
    chunks = group_regions(regions(audio, CHUNK_SECONDS), int(CHUNK_SECONDS * SAMPLE_RATE))
    total_min = max(1, round(duration_s / 60))
    out: list[RawSegment] = []
    for a, b in chunks:
        if cancel.is_set():
            raise JobCancelled()
        with card_full():
            text, confidence = model.transcribe(audio[a:b], language)
        if text:
            out.append(RawSegment(text=text, start_ms=a * 1000 // SAMPLE_RATE, end_ms=b * 1000 // SAMPLE_RATE,
                                  confidence=confidence, words=None))
        end_s = b / SAMPLE_RATE
        on_progress(end_s / duration_s if duration_s else 1.0, f"Transcribing {min(total_min, round(end_s / 60))} of {total_min} min")
    return out


def model_folder(root: Path) -> Path:
    """The folder inside an unpacked release that holds the model: weights and config side by side."""
    for config in sorted(root.rglob("config.json")):
        folder = config.parent
        if any((folder / name).is_file() for name in ("model.safetensors", "pytorch_model.bin", "model.safetensors.index.json")):
            return folder
    raise TranscriptionFailed("The downloaded speech model has no model files.", retryable=True)


def download_zip(url: str, target: Path) -> None:
    """Download and unpack a release zip into `target`. A half-finished download never counts as done."""
    partial = target.with_name(target.name + ".partial")
    shutil.rmtree(partial, ignore_errors=True)
    partial.mkdir(parents=True)
    archive = partial / "release.zip"
    with urllib.request.urlopen(url, timeout=60) as response, archive.open("wb") as out:
        shutil.copyfileobj(response, out, length=8 * 1024 * 1024)
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(partial)
    archive.unlink()
    shutil.rmtree(target, ignore_errors=True)
    partial.rename(target)


class IndicWhisperEngine:
    name = "indic-whisper"

    def __init__(self, settings: Settings, regions: RegionsFn = vad_regions,
                 load_checkpoint: Callable[[Path], WhisperCheckpoint] = WhisperCheckpoint,
                 fetch: Callable[[str, Path], None] = download_zip, resident: Resident = RESIDENT) -> None:
        self._dir = settings.indic_whisper_dir
        self._regions, self._load_checkpoint, self._fetch, self._resident = regions, load_checkpoint, fetch, resident
        self._lock = threading.Lock()

    def load(self) -> None:
        import transformers  # noqa: F401 - fails early if the library is missing; weights come per language

    def _model_for(self, language: str, on_progress: ProgressFn) -> WhisperCheckpoint:
        folder = self._dir / language
        with self._lock:  # one download per language, even if two jobs ask at once
            if not folder.is_dir():
                on_progress(0.0, f"Getting the {LANGUAGE_NAMES[language]} speech model ready (first use only)")
                log.info("downloading IndicWhisper for %s", language)
                try:
                    self._fetch(INDIC_WHISPER_ZIPS[language], folder)
                except OSError as exc:
                    raise TranscriptionFailed("The speech model could not be downloaded.", retryable=True) from exc
        return self._resident.get(f"{self.name}:{language}", lambda: self._load_checkpoint(model_folder(folder)))

    def transcribe(self, wav_path: Path, language: str, duration_s: float, on_progress: ProgressFn,
                   cancel: threading.Event) -> AsrOutput:
        if language not in INDIC_WHISPER_ZIPS:
            raise TranscriptionFailed(f"The {self.name} engine does not support language '{language}'.")
        model = self._model_for(language, on_progress)
        audio = read_wav(wav_path).astype(np.float32) / 32768.0
        try:
            return AsrOutput(transcribe_chunks(model, audio, language, duration_s, self._regions, on_progress, cancel), [])
        finally:
            self._resident.release()


class AudioXSouthEngine:
    name = "audiox-south"

    def __init__(self, settings: Settings, regions: RegionsFn = vad_regions,
                 load_checkpoint: Callable[[Path], WhisperCheckpoint] = WhisperCheckpoint, resident: Resident = RESIDENT,
                 folder: Path | None = None) -> None:
        self._settings = settings
        self._regions, self._load_checkpoint, self._resident = regions, load_checkpoint, resident
        self._folder = folder

    def load(self) -> None:
        """Download the files; the model itself goes into memory when a job needs it."""
        if self._folder is not None:  # supplied at construction (tests)
            return
        from huggingface_hub import snapshot_download

        token = self._settings.hf_token.get_secret_value() if self._settings.hf_token else None
        self._folder = Path(snapshot_download(AUDIOX_REPO, revision=AUDIOX_REVISION, local_dir=self._settings.audiox_dir,
                                              ignore_patterns=["*.png", "*.webp"], token=token))

    def transcribe(self, wav_path: Path, language: str, duration_s: float, on_progress: ProgressFn,
                   cancel: threading.Event) -> AsrOutput:
        assert self._folder is not None, "load() was not called"
        if language not in AUDIOX_LANGUAGES:
            raise TranscriptionFailed(f"The {self.name} engine covers Kannada, Telugu and Tamil, not '{language}'.")
        folder = self._folder
        model = self._resident.get(self.name, lambda: self._load_checkpoint(folder))
        audio = read_wav(wav_path).astype(np.float32) / 32768.0
        try:
            return AsrOutput(transcribe_chunks(model, audio, language, duration_s, self._regions, on_progress, cancel), [])
        finally:
            self._resident.release()
