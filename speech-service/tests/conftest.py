from __future__ import annotations

import numpy as np
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.voice import Voice

RATE = 24000


class FakeModel:
    """Says every sentence as one second of a quiet tone, and records what it was asked to say."""

    rate = RATE

    def __init__(self, amplitude: float = 0.01) -> None:
        self.said: list[tuple[str, str]] = []
        self.closed = False
        self.amplitude = amplitude

    def sentence(self, speaker: str, text: str) -> np.ndarray:
        self.said.append((speaker, text))
        t = np.arange(RATE) / RATE
        return (self.amplitude * np.sin(2 * np.pi * 220 * t)).astype(np.float32)

    def close(self) -> None:
        self.closed = True


@pytest.fixture
def model() -> FakeModel:
    return FakeModel()


@pytest.fixture
def client(model: FakeModel):
    with TestClient(create_app(Voice(lambda: model, idle_seconds=60))) as c:
        yield c
