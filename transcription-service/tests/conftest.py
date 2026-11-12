"""Shared test setup: generated (fictional) audio, fake ASR engine and fake diarizer. No real recordings."""

from __future__ import annotations

import json
import threading
import time
import wave
from pathlib import Path
from typing import Any

import numpy as np
import pytest
import yaml
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator
from referencing import Registry, Resource
from referencing.jsonschema import DRAFT202012

from app.config import Settings
from app.engines.base import AsrOutput, RawSegment, Word
from app.errors import JobCancelled
from app.main import create_app
from app.pipeline.align import Turn

REPO = Path(__file__).resolve().parents[2]
CONTRACTS = REPO / "contracts"
FIXTURES = CONTRACTS / "fixtures" / "transcription"

TEACHER_ID = "usr_01TEST0000000000000000000A"
LECTURE_ID = "lec_01TEST0000000000000000000B"


# --- contract validation -------------------------------------------------------------------------
_YAML_URI = "file:///contracts/openapi/transcription.yaml"
_registry = Registry().with_resources(
    [
        (_YAML_URI, Resource.from_contents(yaml.safe_load((CONTRACTS / "openapi/transcription.yaml").read_text()), default_specification=DRAFT202012)),
        ("file:///contracts/schemas/error.json", Resource.from_contents(json.loads((CONTRACTS / "schemas/error.json").read_text()))),
        ("file:///contracts/schemas/transcript.json", Resource.from_contents(json.loads((CONTRACTS / "schemas/transcript.json").read_text()))),
    ]
)


def contract_validator(name: str) -> Draft202012Validator:
    """name: an OpenAPI component (e.g. 'JobStatus') or 'error' / 'transcript' for the shared schemas."""
    ref = {
        "error": "file:///contracts/schemas/error.json",
        "transcript": "file:///contracts/schemas/transcript.json",
    }.get(name, f"{_YAML_URI}#/components/schemas/{name}")
    return Draft202012Validator({"$ref": ref}, registry=_registry)


def assert_valid(name: str, instance: Any) -> None:
    errors = list(contract_validator(name).iter_errors(instance))
    assert not errors, [e.message for e in errors]


# --- fake models ---------------------------------------------------------------------------------
class FakeEngine:
    """Two sentences: one by SPEAKER_00 (0-6 s), one by SPEAKER_01 (6-8 s), in a single ASR segment."""

    def __init__(self, name: str = "faster-whisper", gate: threading.Event | None = None) -> None:
        self.name = name
        self.gate = gate  # When set, transcribe() blocks until the gate opens (or the job is cancelled).

    def load(self) -> None:
        pass

    def transcribe(self, wav_path, language, duration_s, on_progress, cancel) -> AsrOutput:
        if self.gate is not None:
            while not self.gate.wait(0.01):
                if cancel.is_set():
                    raise JobCancelled()
        words = [
            Word(" Plants", 0, 1000), Word(" make", 1000, 2000), Word(" food.", 2000, 6000),
            Word(" Why", 6000, 7000), Word(" green?", 7000, 8000),
        ]
        on_progress(1.0, "Transcribing 1 of 1 min")
        return AsrOutput([RawSegment(" Plants make food. Why green?", 0, 8000, 0.9, words)], [language])


class FakeDiarizer:
    def load(self) -> None:
        pass

    def diarize(self, wav_path, cancel) -> list[Turn]:
        return [Turn(0, 6000, "SPEAKER_00"), Turn(6000, 8000, "SPEAKER_01")]


class SlowLoader:
    def __init__(self) -> None:
        self.release = threading.Event()

    def load(self) -> None:
        self.release.wait(5)


# --- helpers -------------------------------------------------------------------------------------
def write_tone(path: Path, seconds: float = 2.0, rate: int = 16_000) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    t = np.arange(int(seconds * rate)) / rate
    data = (0.3 * np.sin(2 * np.pi * 220 * t) * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(data.tobytes())


def contract_path(lecture_id: str = LECTURE_ID, ext: str = "wav") -> str:
    return f"/storage/lectures/{TEACHER_ID}/{lecture_id}.{ext}"


def wait_for(client: TestClient, job_id: str, statuses=("completed", "failed"), timeout: float = 30.0) -> dict:
    deadline = time.time() + timeout
    while time.time() < deadline:
        body = client.get(f"/api/v1/transcribe/{job_id}").json()
        if body.get("status") in statuses:
            return body
        time.sleep(0.05)
    raise AssertionError(f"job {job_id} did not reach {statuses}")


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    storage = tmp_path / "storage"
    write_tone(storage / "lectures" / TEACHER_ID / f"{LECTURE_ID}.wav", seconds=8)
    return Settings(storage_path=storage, job_dir=tmp_path / "jobs", preload="")


@pytest.fixture
def make_client(settings: Settings):
    clients: list[TestClient] = []

    def _make(factories: dict | None = None, preload: bool = True, **overrides) -> TestClient:
        s = settings.model_copy(update=overrides)
        f = factories if factories is not None else {"faster-whisper": FakeEngine, "pyannote": FakeDiarizer}
        client = TestClient(create_app(s, f))
        client.__enter__()
        clients.append(client)
        if not preload:
            return client
        # Load the fake models up front so submit does not see "loading".
        for name in f:
            client.app.state.registry.ensure_loading(name)
        deadline = time.time() + 5
        while time.time() < deadline and any(client.app.state.registry.state(n) == "loading" for n in f):
            time.sleep(0.01)
        return client

    yield _make
    for c in clients:
        c.__exit__(None, None, None)


@pytest.fixture
def client(make_client) -> TestClient:
    return make_client()


def submit_body(**overrides) -> dict:
    body = {"lecture_id": LECTURE_ID, "audio_path": contract_path(), "model": "english", "language": "en"}
    body.update(overrides)
    return body
