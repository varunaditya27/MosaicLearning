"""IndicConformer engine: chunking, CTC word timing, the engine with a fake model, and an opt-in run of the
real model on synthetic (macOS voice) Hindi. Fictional words only."""

from __future__ import annotations

import os
import shutil
import subprocess
import threading
from pathlib import Path

import numpy as np
import pytest

from app.config import Settings
from app.engines.indic_conformer import BLANK_ID, FRAME_MS, IndicConformerEngine, ctc_words, group_regions, log_softmax
from app.errors import JobCancelled, TranscriptionFailed
from tests.conftest import assert_valid, submit_body, wait_for, write_tone

S = 16_000  # samples per second


# --- group_regions -------------------------------------------------------------------------------
def test_group_regions_merges_up_to_the_limit():
    regions = [(0, 3 * S), (4 * S, 7 * S), (8 * S, 12 * S), (13 * S, 15 * S)]
    assert group_regions(regions, 10 * S) == [(0, 7 * S), (8 * S, 15 * S)]


def test_group_regions_keeps_an_overlong_region_alone():
    assert group_regions([(0, 12 * S), (13 * S, 14 * S)], 10 * S) == [(0, 12 * S), (13 * S, 14 * S)]


def test_group_regions_empty():
    assert group_regions([], 10 * S) == []


# --- ctc_words -----------------------------------------------------------------------------------
VOCAB = ["x"] * (BLANK_ID + 1)
VOCAB[1], VOCAB[2], VOCAB[3] = "▁पौ", "धे", "▁हरी"


def logprobs_for(path: list[int], p: float = 0.9) -> np.ndarray:
    """(frames, vocab) log-probabilities whose argmax follows `path`, the chosen token at probability p."""
    probs = np.full((len(path), len(VOCAB)), (1 - p) / (len(VOCAB) - 1))
    probs[np.arange(len(path)), path] = p
    return np.log(probs)


def test_ctc_words_joins_subword_tokens_and_times_them():
    path = [1, 1, BLANK_ID, 2, BLANK_ID, BLANK_ID, 3, 3, 3]
    words = ctc_words(logprobs_for(path), VOCAB)
    assert [(w, s, e) for w, s, e, _ in words] == [("पौधे", 0, 4 * FRAME_MS), ("हरी", 6 * FRAME_MS, 9 * FRAME_MS)]
    assert all(p == pytest.approx(0.9) for *_, p in words)


def test_ctc_words_repeated_token_after_blank_is_emitted_twice():
    words = ctc_words(logprobs_for([3, BLANK_ID, 3]), VOCAB)
    assert [w for w, *_ in words] == ["हरी", "हरी"]


def test_ctc_words_leading_continuation_token_starts_a_word_and_offset_applies():
    words = ctc_words(logprobs_for([2, 2, BLANK_ID]), VOCAB, offset_ms=5000)
    assert words[0][:3] == ("धे", 5000, 5000 + 2 * FRAME_MS)


def test_ctc_words_all_blank_is_empty():
    assert ctc_words(logprobs_for([BLANK_ID] * 5), VOCAB) == []


def test_log_softmax_rows_sum_to_one():
    x = np.random.default_rng(0).normal(size=(4, 7))
    assert np.exp(log_softmax(x)).sum(axis=-1) == pytest.approx(np.ones(4))


# --- engine with a fake model --------------------------------------------------------------------
class FakeModel:
    """Returns one canned frame path per chunk, in order; records the chunk lengths it was given."""

    def __init__(self, paths: list[list[int]]) -> None:
        self.vocab = {"hi": VOCAB}
        self._paths = iter(paths)
        self.chunk_lengths: list[int] = []

    def supports(self, language: str) -> bool:
        return language == "hi"

    def logprobs(self, audio: np.ndarray, language: str) -> np.ndarray:
        self.chunk_lengths.append(len(audio))
        return logprobs_for(next(self._paths), 0.8)


@pytest.fixture
def wav(tmp_path) -> Path:
    path = tmp_path / "a.wav"
    write_tone(path, seconds=8)
    return path


def engine_with(model, regions, **settings) -> IndicConformerEngine:
    return IndicConformerEngine(Settings(**settings), model=model, regions=lambda audio, max_s: regions)


def test_engine_one_segment_per_chunk_with_absolute_word_times(wav):
    regions = [(0, 2 * S), (3 * S, 4 * S), (5 * S, 8 * S)]  # max 4 s: chunks 0-4 s and 5-8 s
    model = FakeModel([[1, 2, BLANK_ID, 3], [3, BLANK_ID]])
    progress: list[float] = []
    out = engine_with(model, regions, indic_chunk_max_seconds=4).transcribe(
        wav, "hi", 8.0, lambda f, m: progress.append(f), threading.Event()
    )
    assert model.chunk_lengths == [4 * S, 3 * S]
    a, b = out.segments
    assert (a.text, a.start_ms, a.end_ms) == ("पौधे हरी", 0, 4 * FRAME_MS)
    assert [(w.text, w.start_ms, w.end_ms) for w in a.words] == [(" पौधे", 0, 160), (" हरी", 240, 320)]
    assert (b.text, b.start_ms, b.end_ms) == ("हरी", 5000, 5000 + FRAME_MS)
    assert a.confidence == pytest.approx(0.8)
    assert progress[-1] == pytest.approx(1.0) and out.detected_languages == []


def test_engine_skips_chunks_without_words(wav):
    model = FakeModel([[BLANK_ID, BLANK_ID], [3]])
    out = engine_with(model, [(0, S), (6 * S, 7 * S)], indic_chunk_max_seconds=2).transcribe(
        wav, "hi", 8.0, lambda f, m: None, threading.Event()
    )
    assert [s.text for s in out.segments] == ["हरी"]


def test_engine_cancel_between_chunks(wav):
    cancel = threading.Event()
    cancel.set()
    with pytest.raises(JobCancelled):
        engine_with(FakeModel([[1]]), [(0, S)]).transcribe(wav, "hi", 8.0, lambda f, m: None, cancel)


def test_engine_rejects_unsupported_language(wav):
    with pytest.raises(TranscriptionFailed, match="does not support"):
        engine_with(FakeModel([]), []).transcribe(wav, "kn", 8.0, lambda f, m: None, threading.Event())


def test_incomplete_existing_model_resumes_download(tmp_path, monkeypatch):
    import huggingface_hub
    from app.engines import indic_conformer

    assets = tmp_path / "assets"
    assets.mkdir()
    (assets / "encoder.onnx").write_bytes(b"encoder")
    calls = []
    model = object()

    def load_model(_path, _threads):
        if not (assets / "ctc_decoder.onnx").exists():
            raise FileNotFoundError("missing decoder")
        return model

    def download(*_args, **_kwargs):
        calls.append(True)
        (assets / "ctc_decoder.onnx").write_bytes(b"decoder")

    monkeypatch.setattr(indic_conformer, "OnnxConformer", load_model)
    monkeypatch.setattr(huggingface_hub, "snapshot_download", download)
    engine = IndicConformerEngine(Settings(indic_conformer_dir=tmp_path))
    engine.load()
    assert calls == [True] and engine._model is model


# --- through the API -----------------------------------------------------------------------------
def test_indic_request_runs_indic_conformer(make_client):
    model = FakeModel([[1, 2, BLANK_ID, 3]])

    def factory():
        return IndicConformerEngine(Settings(), model=model, regions=lambda audio, max_s: [(0, 2 * S)])

    client = make_client({"indic-conformer": factory})
    r = client.post("/api/v1/transcribe", json=submit_body(model="indic", language="hi", speaker_detection=False))
    assert r.status_code == 202, r.text
    assert wait_for(client, r.json()["job_id"])["status"] == "completed"
    result = client.get(f"/api/v1/transcribe/{r.json()['job_id']}/result").json()
    assert_valid("transcript", result)
    assert result["metadata"]["engine"] == "indic-conformer" and result["metadata"]["language"] == "hi"
    assert result["transcription"]["full_text"] == "पौधे हरी"


# --- real model (opt in) -------------------------------------------------------------------------
MODEL_DIR = Path(os.environ.get("INDIC_CONFORMER_DIR", "/var/lib/transcription/models/indic-conformer-600m-multilingual"))


@pytest.mark.slow
@pytest.mark.skipif(shutil.which("say") is None, reason="needs macOS `say` (voice Lekha) to synthesise Hindi")
@pytest.mark.skipif(not (MODEL_DIR / "assets" / "encoder.onnx").is_file(), reason="IndicConformer files not present; set INDIC_CONFORMER_DIR")
def test_real_indic_conformer_on_synthetic_hindi(tmp_path):
    """Run with: INDIC_CONFORMER_DIR=<folder> pytest -m slow tests/engines/test_indic_conformer.py"""
    from app.pipeline.preprocess import to_wav

    aiff = tmp_path / "hi.aiff"
    subprocess.run(["say", "-v", "Lekha", "-o", str(aiff), "पौधे अपना भोजन पत्तियों में बनाते हैं।"], check=True)
    audio = to_wav(aiff, tmp_path / "hi.wav", max_duration_s=60)

    engine = IndicConformerEngine(Settings(indic_conformer_dir=MODEL_DIR))
    engine.load()
    out = engine.transcribe(audio.wav_path, "hi", audio.duration_s, lambda f, m: None, threading.Event())

    text = " ".join(s.text for s in out.segments)
    # The synthetic voice blurs some vowel signs (पौधे came back as पौधी), so check sturdier words.
    assert "भोजन" in text and "बनाते" in text
    assert all(0 <= s.confidence <= 1 and s.words for s in out.segments)
    words = [w for s in out.segments for w in s.words]
    assert all(w.start_ms <= w.end_ms <= audio.duration_s * 1000 + FRAME_MS for w in words)
