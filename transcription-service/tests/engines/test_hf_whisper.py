"""IndicWhisper and AudioX-South with fake checkpoints: chunking into segments, languages each one covers, and the
per-language download of IndicWhisper. The real models are not loaded here."""

from __future__ import annotations

import threading
from pathlib import Path

import pytest

from app.config import Settings
from app.engines.hf_whisper import AudioXSouthEngine, IndicWhisperEngine, Resident, model_folder
from app.errors import JobCancelled, TranscriptionFailed
from tests.conftest import write_tone

S = 16_000


class FakeCheckpoint:
    def __init__(self, folder: Path | None = None) -> None:
        self.folder, self.closed, self.calls = folder, False, []

    def transcribe(self, audio, language):
        self.calls.append((len(audio), language))
        return f"part {len(self.calls)}", 0.8

    def close(self) -> None:
        self.closed = True


def two_regions(audio, max_seconds):
    return [(0, 1 * S), (4 * S, 6 * S)]  # 0-1 s and 4-6 s fit in one 28 s window


def separate_regions(audio, max_seconds):
    return [(0, 1 * S), (int(max_seconds) * S + S, int(max_seconds) * S + 2 * S)]


def run(engine, tmp_path, language="kn", cancel=None):
    wav = tmp_path / "a.wav"
    write_tone(wav, seconds=31)
    progress = []
    out = engine.transcribe(wav, language, 31.0, lambda f, m: progress.append(m), cancel or threading.Event())
    return out, progress


def test_audiox_makes_one_segment_per_chunk_with_its_times_and_confidence(tmp_path):
    engine = AudioXSouthEngine(Settings(), regions=separate_regions, load_checkpoint=FakeCheckpoint, resident=Resident(), folder=Path('.'))
    out, _ = run(engine, tmp_path)
    assert [(s.text, s.start_ms, s.end_ms, s.confidence, s.words) for s in out.segments] == [
        ("part 1", 0, 1000, 0.8, None), ("part 2", 29000, 30000, 0.8, None)]


def test_close_regions_share_one_whisper_window(tmp_path):
    model = FakeCheckpoint()
    out, _ = run(AudioXSouthEngine(Settings(), regions=two_regions, load_checkpoint=lambda f: model, resident=Resident(), folder=Path('.')), tmp_path)
    assert len(out.segments) == 1 and model.calls == [(6 * S, "kn")]


def test_audiox_does_not_cover_hindi(tmp_path):
    with pytest.raises(TranscriptionFailed):
        run(AudioXSouthEngine(Settings(), regions=two_regions, load_checkpoint=FakeCheckpoint, resident=Resident(), folder=Path('.')), tmp_path, language="hi")


def test_cancel_stops_between_chunks(tmp_path):
    cancel = threading.Event()
    cancel.set()
    with pytest.raises(JobCancelled):
        run(AudioXSouthEngine(Settings(), regions=two_regions, load_checkpoint=FakeCheckpoint, resident=Resident(), folder=Path('.')), tmp_path, cancel=cancel)


def test_indic_whisper_downloads_a_language_once_and_frees_the_model_after_each_job(tmp_path):
    fetched, loaded = [], []

    def fetch(url, target):
        fetched.append(url)
        (target / "release" / "whisper-medium").mkdir(parents=True)
        (target / "release" / "whisper-medium" / "config.json").write_text("{}")
        (target / "release" / "whisper-medium" / "pytorch_model.bin").write_text("")

    def load(folder):
        loaded.append(FakeCheckpoint(folder))
        return loaded[-1]

    engine = IndicWhisperEngine(Settings(indic_whisper_dir=tmp_path / "models"), regions=two_regions, load_checkpoint=load, fetch=fetch,
                               resident=Resident())
    _, progress = run(engine, tmp_path, "kn")
    run(engine, tmp_path, "kn")
    run(engine, tmp_path, "ta")
    assert [u.rsplit("/", 1)[1] for u in fetched] == ["kannada_models.zip", "tamil_models.zip"]
    assert len(loaded) == 3 and all(m.closed for m in loaded)
    assert loaded[0].folder.name == "whisper-medium"
    assert progress[0] == "Getting the Kannada speech model ready (first use only)"


def test_model_folder_needs_weights_next_to_the_config(tmp_path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "config.json").write_text("{}")
    with pytest.raises(TranscriptionFailed):
        model_folder(tmp_path)


def test_the_two_engines_share_one_model_slot_and_each_job_frees_it(tmp_path):
    shared, made = Resident(), []

    def load(folder):
        made.append(FakeCheckpoint(folder))
        return made[-1]

    (tmp_path / "models" / "kn" / "m").mkdir(parents=True)
    (tmp_path / "models" / "kn" / "m" / "config.json").write_text("{}")
    (tmp_path / "models" / "kn" / "m" / "model.safetensors").write_text("")
    indic = IndicWhisperEngine(Settings(indic_whisper_dir=tmp_path / "models"), regions=two_regions, load_checkpoint=load, resident=shared)
    audiox = AudioXSouthEngine(Settings(), regions=two_regions, load_checkpoint=load, resident=shared, folder=tmp_path)
    run(audiox, tmp_path)
    run(indic, tmp_path)
    run(audiox, tmp_path)
    assert len(made) == 3 and all(m.closed for m in made)


def test_control_tokens_are_removed_from_the_text():
    from app.engines.hf_whisper import CONTROL_TOKEN
    assert CONTROL_TOKEN.sub("", "<|startoftranscript|><|kn|><|transcribe|><|notimestamps|> ಸಸ್ಯಗಳು").strip() == "ಸಸ್ಯಗಳು"


class OutOfMemoryError(RuntimeError):
    """Stands in for torch's error of the same name."""


def test_a_full_graphics_card_on_load_is_a_retryable_failure_and_the_next_try_loads(tmp_path):
    attempts = []

    def load(folder):
        attempts.append(1)
        if len(attempts) == 1:
            raise OutOfMemoryError("CUDA out of memory")
        return FakeCheckpoint()

    engine = AudioXSouthEngine(Settings(), regions=two_regions, load_checkpoint=load, resident=Resident(), folder=Path("."))
    with pytest.raises(TranscriptionFailed) as failed:
        run(engine, tmp_path)
    assert failed.value.retryable and "graphics card is full" in failed.value.detail
    out, _ = run(engine, tmp_path)
    assert len(out.segments) == 1


def test_other_errors_on_load_are_not_hidden(tmp_path):
    def load(folder):
        raise ValueError("bad weights")

    engine = AudioXSouthEngine(Settings(), regions=two_regions, load_checkpoint=load, resident=Resident(), folder=Path("."))
    with pytest.raises(ValueError):
        run(engine, tmp_path)


def test_the_model_is_freed_even_when_the_job_is_cancelled(tmp_path):
    made = []

    def load(folder):
        made.append(FakeCheckpoint(folder))
        return made[-1]

    cancel = threading.Event()
    cancel.set()
    engine = AudioXSouthEngine(Settings(), regions=two_regions, load_checkpoint=load, resident=Resident(), folder=Path("."))
    with pytest.raises(JobCancelled):
        run(engine, tmp_path, cancel=cancel)
    assert made[0].closed
