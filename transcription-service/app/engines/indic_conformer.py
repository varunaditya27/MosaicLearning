"""Indic engine: AI4Bharat IndicConformer 600M multilingual, CTC decoding on CPU.

Model: https://huggingface.co/ai4bharat/indic-conformer-600m-multilingual (MIT, gated: accept its terms with
the account behind HF_TOKEN). The model repo ships its own loader that needs `transformers` and
`trust_remote_code`; we do not run it. This module follows the same steps as the repo's `model_onnx.py`
(TorchScript preprocessor -> ONNX encoder -> ONNX CTC decoder, greedy, per-language vocabulary mask) with
only torch and onnxruntime, which the service already has.

Measured in the spike (synthetic Hindi speech, 8 GB Mac):
- Long inputs lose words: a 30 s pass dropped most of seconds 4-15. Audio is therefore cut into chunks of
  at most `indic_chunk_max_seconds` (10 s: 3.0% CER, vs 29.5% with 30 s chunks) at VAD speech regions.
- Peak memory levels off at about 2.7 GB whatever the length (10 and 30 min tested).
- One encoder frame is 80 ms (measured: 10 ms features, 8x subsampling); word times come from the CTC path.
- The output has no punctuation, so speaker alignment splits sentences at pauses only.
"""

from __future__ import annotations

import json
import logging
import threading
from pathlib import Path
from typing import Callable

import numpy as np

from app.config import Settings
from app.engines.base import AsrOutput, ProgressFn, RawSegment, Word
from app.errors import JobCancelled, TranscriptionFailed
from app.pipeline.preprocess import read_wav

log = logging.getLogger(__name__)

REPO_ID = "ai4bharat/indic-conformer-600m-multilingual"
REVISION = "2a77d305038dfc502fd9464e7d028b90381976cb"  # The revision measured in the spike.
# Only the CTC path is used: skip the RNNT decoder and joint networks.
IGNORE_PATTERNS = ["assets/rnnt_decoder.onnx", "assets/joint_*", "*.py", "*.png"]
BLANK_ID = 256  # From the model's config.json at REVISION.
FRAME_MS = 80
SAMPLE_RATE = 16_000
WORD_START = "▁"  # SentencePiece marker that starts a new word.

# speech_regions(audio float32 in [-1, 1], max chunk seconds) -> [(start_sample, end_sample)]
RegionsFn = Callable[[np.ndarray, float], list[tuple[int, int]]]


def vad_regions(audio: np.ndarray, max_seconds: float) -> list[tuple[int, int]]:
    """Speech regions from the Silero VAD bundled with faster-whisper (checked against 1.2.1).

    max_speech_duration_s splits any longer region, so every region is at most `max_seconds`.
    """
    from faster_whisper.vad import VadOptions, get_speech_timestamps

    opts = VadOptions(min_silence_duration_ms=300, speech_pad_ms=200, max_speech_duration_s=max_seconds)
    return [(r["start"], r["end"]) for r in get_speech_timestamps(audio, opts, sampling_rate=SAMPLE_RATE)]


def group_regions(regions: list[tuple[int, int]], max_samples: int) -> list[tuple[int, int]]:
    """Merge neighbouring speech regions into chunks no longer than `max_samples` (gaps included).

    A region that is already longer than `max_samples` stays a chunk of its own.
    """
    chunks: list[tuple[int, int]] = []
    for start, end in regions:
        if chunks and end - chunks[-1][0] <= max_samples:
            chunks[-1] = (chunks[-1][0], end)
        else:
            chunks.append((start, end))
    return chunks


def log_softmax(x: np.ndarray) -> np.ndarray:
    m = x.max(axis=-1, keepdims=True)
    return x - m - np.log(np.exp(x - m).sum(axis=-1, keepdims=True))


def ctc_words(logprobs: np.ndarray, vocab: list[str], offset_ms: int = 0) -> list[tuple[str, int, int, float]]:
    """Greedy CTC over (frames, vocab) log-probabilities -> [(word, start_ms, end_ms, probability)].

    A token's time span is the frames it is emitted on; a word runs from its first token to its last. The
    word's probability is the mean, over its tokens, of the mean frame probability of the chosen token.
    """
    path = logprobs.argmax(axis=-1)
    best = np.exp(logprobs.max(axis=-1))
    tokens: list[tuple[str, int, int, float]] = []  # (token, first frame, end frame, mean prob)
    cur, start = None, 0
    for f, tok in enumerate([*path.tolist(), BLANK_ID]):
        if cur is not None and tok != cur:
            tokens.append((vocab[cur], start, f, float(best[start:f].mean())))
            cur = None
        if tok != BLANK_ID and tok != cur:
            cur, start = tok, f

    words: list[list] = []  # [text, start frame, end frame, [token probs]]
    for tok, f0, f1, p in tokens:
        if tok.startswith(WORD_START) or not words:
            words.append([tok.replace(WORD_START, ""), f0, f1, [p]])
        else:
            words[-1][0] += tok
            words[-1][2] = f1
            words[-1][3].append(p)
    return [
        (text, offset_ms + f0 * FRAME_MS, offset_ms + f1 * FRAME_MS, float(np.mean(ps)))
        for text, f0, f1, ps in words
        if text
    ]


class OnnxConformer:
    """The model files on disk -> per-language CTC log-probabilities for one chunk of audio."""

    def __init__(self, model_dir: Path, cpu_threads: int = 0) -> None:
        import onnxruntime as ort
        import torch

        assets = model_dir / "assets"
        so = ort.SessionOptions()
        if cpu_threads > 0:
            so.intra_op_num_threads = cpu_threads
        cpu = ["CPUExecutionProvider"]
        self._torch = torch
        self._pre = torch.jit.load(str(assets / "preprocessor.ts"), map_location="cpu")
        self._encoder = ort.InferenceSession(str(assets / "encoder.onnx"), so, providers=cpu)
        self._ctc = ort.InferenceSession(str(assets / "ctc_decoder.onnx"), so, providers=cpu)
        self.vocab: dict[str, list[str]] = json.loads((assets / "vocab.json").read_text(encoding="utf-8"))
        self._masks: dict[str, list] = json.loads((assets / "language_masks.json").read_text(encoding="utf-8"))

    def supports(self, language: str) -> bool:
        return language in self.vocab and language in self._masks

    def logprobs(self, audio: np.ndarray, language: str) -> np.ndarray:
        torch = self._torch
        wav = torch.from_numpy(np.ascontiguousarray(audio, dtype=np.float32)).unsqueeze(0)
        with torch.inference_mode():
            feats, length = self._pre(input_signal=wav, length=torch.tensor([wav.shape[-1]]))
        enc, enc_len = self._encoder.run(
            ["outputs", "encoded_lengths"], {"audio_signal": feats.numpy(), "length": length.numpy()}
        )
        lp = self._ctc.run(["logprobs"], {"encoder_output": enc})[0]
        return log_softmax(lp[0, : int(enc_len[0])][:, self._masks[language]])


class IndicConformerEngine:
    name = "indic-conformer"

    def __init__(self, settings: Settings, model: OnnxConformer | None = None, regions: RegionsFn = vad_regions) -> None:
        self._settings = settings
        self._model = model
        self._regions = regions

    def load(self) -> None:
        if self._model is not None:  # Supplied at construction (tests).
            return
        model_dir = self._settings.indic_conformer_dir
        if (model_dir / "assets" / "encoder.onnx").is_file():
            try:
                self._model = OnnxConformer(model_dir, self._settings.cpu_threads)
                return
            except Exception as exc:
                log.warning("Could not load existing IndicConformer files (%s); checking the download", type(exc).__name__)
        # Real files under local_dir: onnxruntime refuses external weights reached through cache symlinks.
        from huggingface_hub import snapshot_download

        token = self._settings.hf_token.get_secret_value() if self._settings.hf_token else None
        log.info("downloading %s into the model directory", REPO_ID)
        snapshot_download(
            REPO_ID, revision=REVISION, local_dir=model_dir, ignore_patterns=IGNORE_PATTERNS, token=token
        )
        self._model = OnnxConformer(model_dir, self._settings.cpu_threads)

    def transcribe(
        self,
        wav_path: Path,
        language: str,
        duration_s: float,
        on_progress: ProgressFn,
        cancel: threading.Event,
    ) -> AsrOutput:
        assert self._model is not None, "load() was not called"
        if not self._model.supports(language):
            raise TranscriptionFailed(f"The {self.name} engine does not support language '{language}'.")

        audio = read_wav(wav_path).astype(np.float32) / 32768.0
        max_s = self._settings.indic_chunk_max_seconds
        chunks = group_regions(self._regions(audio, max_s), int(max_s * SAMPLE_RATE))
        vocab = self._model.vocab[language]
        total_min = max(1, round(duration_s / 60))

        out: list[RawSegment] = []
        for a, b in chunks:
            if cancel.is_set():
                raise JobCancelled()
            offset_ms = a * 1000 // SAMPLE_RATE
            words = ctc_words(self._model.logprobs(audio[a:b], language), vocab, offset_ms)
            if words:
                out.append(
                    RawSegment(
                        text=" ".join(w for w, *_ in words),
                        start_ms=words[0][1],
                        end_ms=words[-1][2],
                        confidence=min(1.0, max(0.0, float(np.mean([p for *_, p in words])))),
                        words=[Word(" " + w, s, e) for w, s, e, _ in words],
                    )
                )
            end_s = b / SAMPLE_RATE
            on_progress(end_s / duration_s if duration_s else 1.0, f"Transcribing {min(total_min, round(end_s / 60))} of {total_min} min")
        # The engine is told the language; it does not detect one.
        return AsrOutput(out, [])
