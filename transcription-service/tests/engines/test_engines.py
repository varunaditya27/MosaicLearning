"""Engine selection, registry states, and an opt-in smoke test with the real English engine."""

from __future__ import annotations

import shutil
import subprocess
import threading
import time

import pytest

from app.config import Settings
from app.engines.registry import ModelRegistry, engine_name_for


def test_engine_selection():
    s = Settings(indic_engine="indic-whisper")
    assert engine_name_for("english", None, s) == "faster-whisper"
    assert engine_name_for("indic", None, s) == "indic-whisper"
    assert engine_name_for("indic", "audiox-south", s) == "audiox-south"


class Ok:
    def load(self):
        pass


class Boom:
    def load(self):
        raise RuntimeError("no weights")


def _settle(reg: ModelRegistry, name: str) -> str:
    deadline = time.time() + 5
    while reg.state(name) == "loading" and time.time() < deadline:
        time.sleep(0.01)
    return reg.state(name)


def test_registry_states():
    reg = ModelRegistry({"ok": Ok, "boom": Boom})
    assert reg.state("ok") == "unloaded"
    reg.ensure_loading("ok")
    reg.ensure_loading("boom")
    assert _settle(reg, "ok") == "ready" and isinstance(reg.get("ok"), Ok)
    assert _settle(reg, "boom") == "failed"
    assert reg.ensure_loading("missing") == "failed"


@pytest.mark.slow
@pytest.mark.skipif(shutil.which("say") is None, reason="needs macOS `say` to synthesise fictional speech")
def test_real_whisper_on_synthetic_speech(tmp_path):
    """Downloads a small Whisper model. Run with: pytest -m slow"""
    from app.engines.english_whisper import EnglishWhisperEngine
    from app.pipeline.preprocess import to_wav

    aiff = tmp_path / "speech.aiff"
    subprocess.run(["say", "-o", str(aiff), "Plants make their own food using sunlight, water and air."], check=True)
    audio = to_wav(aiff, tmp_path / "speech.wav", max_duration_s=60)

    engine = EnglishWhisperEngine(Settings(whisper_model="tiny.en"))
    engine.load()
    progress: list[float] = []
    out = engine.transcribe(audio.wav_path, "en", audio.duration_s, lambda f, m: progress.append(f), threading.Event())

    text = " ".join(s.text for s in out.segments).lower()
    assert "plants" in text and "sunlight" in text
    assert all(0 <= s.confidence <= 1 and s.words for s in out.segments)
    assert progress and out.detected_languages == ["en"]
