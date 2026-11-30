"""English engine: the graphics card when there is one, the processor when not or when it is full. The real library is
replaced by fakes, so no model is loaded."""

from __future__ import annotations

import sys
import types

import pytest

from app.config import Settings
from app.engines.english_whisper import EnglishWhisperEngine


@pytest.fixture
def libraries(monkeypatch):
    """Fake faster_whisper and ctranslate2. `state` records every model built and sets what the card does."""
    state = {"cards": 1, "full": False, "built": []}

    class Model:
        def __init__(self, path, device, compute_type, cpu_threads=0):
            if device == "cuda" and state["full"]:
                raise RuntimeError("CUDA failed with error out of memory")
            state["built"].append((device, compute_type))

    faster = types.ModuleType("faster_whisper")
    faster.WhisperModel = Model
    ct2 = types.ModuleType("ctranslate2")
    ct2.get_cuda_device_count = lambda: state["cards"]
    monkeypatch.setitem(sys.modules, "faster_whisper", faster)
    monkeypatch.setitem(sys.modules, "ctranslate2", ct2)
    return state


def engine(**settings):
    e = EnglishWhisperEngine(Settings(**settings))
    e._path = "weights"
    return e


def test_it_uses_the_card_when_there_is_one(libraries):
    engine()._open()
    assert libraries["built"] == [("cuda", "int8_float16")]


def test_it_uses_the_processor_when_there_is_no_card_or_it_is_switched_off(libraries):
    libraries["cards"] = 0
    engine()._open()
    libraries["cards"] = 1
    engine(device="cpu")._open()
    assert libraries["built"] == [("cpu", "int8"), ("cpu", "int8")]


def test_a_full_card_means_the_processor_not_a_failed_job(libraries):
    libraries["full"] = True
    engine()._open()
    assert libraries["built"] == [("cpu", "int8")]


def test_other_errors_are_not_hidden(libraries, monkeypatch):
    def broken(*a, **k):
        raise RuntimeError("Library libcublas.so.12 is not found")

    monkeypatch.setattr(sys.modules["faster_whisper"], "WhisperModel", broken)
    with pytest.raises(RuntimeError, match="libcublas"):
        engine()._open()
