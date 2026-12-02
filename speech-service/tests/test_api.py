import asyncio
import io

import numpy as np
import pytest
import soundfile as sf

from app.voice import Voice
from tests.conftest import RATE, FakeModel


def speak(client, **body):
    return client.post("/api/v1/speak", json={"text": "पहला वाक्य। दूसरा वाक्य।", "language": "hi", **body})


def test_a_request_returns_a_wav_with_one_voice_per_language(client, model):
    r = speak(client)
    assert r.status_code == 200 and r.headers["content-type"] == "audio/wav"
    samples, rate = sf.read(io.BytesIO(r.content))
    assert rate == RATE and samples.ndim == 1
    assert len(samples) > 2 * RATE  # two one-second sentences and the pause
    assert [s for s, _ in model.said] == ["Divya", "Divya"]
    for language, speaker in (("kn", "Anu"), ("te", "Lalitha"), ("ta", "Jaya")):
        model.said.clear()
        assert speak(client, language=language).status_code == 200
        assert model.said[0][0] == speaker


def test_every_sentence_comes_out_at_the_same_loudness(client):
    samples, _ = sf.read(io.BytesIO(speak(client).content))
    assert 0.07 < float(np.sqrt(np.mean(samples[: RATE // 2] ** 2))) < 0.09  # the model said it at 0.01


@pytest.mark.parametrize("body", [{"language": "en"}, {"language": "xx"}, {"text": ""}, {"text": "x" * 4001}, {"extra": 1}])
def test_bad_requests_are_400_problems_that_do_not_echo_the_text(client, body):
    r = speak(client, **body)
    assert r.status_code == 400 and r.headers["content-type"] == "application/problem+json"
    assert r.json()["code"] == "validation_failed" and "वाक्य" not in r.text


def test_blank_text_is_refused(client):
    assert speak(client, text="   ").status_code == 400


def test_a_model_that_cannot_load_is_a_retryable_503():
    def broken():
        raise OSError("gated")

    from fastapi.testclient import TestClient
    from app.main import create_app
    with TestClient(create_app(Voice(broken, 60))) as c:
        r = speak(c)
    assert r.status_code == 503 and r.json()["code"] == "upstream_unavailable" and r.json()["retryable"] is True


def test_a_silent_model_is_a_retryable_502():
    from fastapi.testclient import TestClient
    from app.main import create_app
    with TestClient(create_app(Voice(lambda: FakeModel(amplitude=0.0), 60))) as c:
        r = speak(c)
    assert r.status_code == 502 and r.json()["retryable"] is True


def test_health_says_whether_the_model_is_loaded(client):
    assert client.get("/api/v1/health").json() == {"status": "ok", "model_loaded": False}
    speak(client)
    assert client.get("/api/v1/health").json() == {"status": "ok", "model_loaded": True}


async def test_the_model_is_freed_after_the_idle_time_and_loaded_again_on_demand():
    models: list[FakeModel] = []

    def load():
        models.append(FakeModel())
        return models[-1]

    voice = Voice(load, idle_seconds=0.05)
    await voice.speak("One.", "hi")
    assert voice.loaded
    task = asyncio.create_task(voice.free_when_idle(check_every=0.02))
    await asyncio.sleep(0.3)
    task.cancel()
    assert not voice.loaded and models[0].closed
    await voice.speak("Two.", "hi")
    assert len(models) == 2


async def test_requests_are_served_one_at_a_time():
    running, peak = 0, 0

    class Slow(FakeModel):
        def sentence(self, speaker, text):
            nonlocal running, peak
            running += 1
            peak = max(peak, running)
            import time
            time.sleep(0.02)
            running -= 1
            return super().sentence(speaker, text)

    voice = Voice(lambda: Slow(), 60)
    await asyncio.gather(*(voice.speak("A. B.", "hi") for _ in range(4)))
    assert peak == 1
