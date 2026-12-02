from __future__ import annotations

import io

import httpx
import numpy as np
import pytest
import soundfile as sf

from app.errors import AppError
from app.render.video.cues import spread_words
from app.render.video.tts import RemoteNarrator


def wav(seconds: float = 2.0, rate: int = 24000) -> bytes:
    out = io.BytesIO()
    sf.write(out, np.zeros(int(seconds * rate), dtype=np.float32) + 0.01, rate, format="WAV")
    return out.getvalue()


def narrator(handler) -> RemoteNarrator:
    return RemoteNarrator(httpx.AsyncClient(base_url="http://speech.test", transport=httpx.MockTransport(handler)), "kn")


async def test_the_audio_is_saved_and_measured_and_no_word_times_are_claimed(tmp_path):
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = request.read()
        return httpx.Response(200, content=wav(2.5), headers={"content-type": "audio/wav"})

    speech = await narrator(handler).synthesize("  ನಮಸ್ಕಾರ   ಮಕ್ಕಳೇ  ", tmp_path / "a.wav")
    assert abs(speech.seconds - 2.5) < 0.01 and speech.starts == []
    assert (tmp_path / "a.wav").read_bytes()[:4] == b"RIFF"
    assert b'"language":"kn"' in seen["body"].replace(b" ", b"") and "ನಮಸ್ಕಾರ ಮಕ್ಕಳೇ".encode() in seen["body"]


@pytest.mark.parametrize("status,retryable,code", [(503, True, "upstream_unavailable"), (502, True, "upstream_unavailable"),
                                                    (400, False, "generation_failed")])
async def test_a_failing_speech_service_is_an_error_that_says_whether_to_retry(tmp_path, status, retryable, code):
    with pytest.raises(AppError) as e:
        await narrator(lambda r: httpx.Response(status, json={})).synthesize("text", tmp_path / "a.wav")
    assert e.value.retryable is retryable and e.value.code == code


async def test_an_unreachable_speech_service_is_a_retryable_503(tmp_path):
    def down(request):
        raise httpx.ConnectError("down")

    with pytest.raises(AppError) as e:
        await narrator(down).synthesize("text", tmp_path / "a.wav")
    assert e.value.status == 503 and e.value.retryable


async def test_a_reply_that_is_not_audio_is_refused(tmp_path):
    with pytest.raises(AppError) as e:
        await narrator(lambda r: httpx.Response(200, content=b"not audio")).synthesize("text", tmp_path / "a.wav")
    assert e.value.code == "generation_failed" and e.value.retryable


async def test_empty_text_is_refused_before_any_request(tmp_path):
    def never(request):
        raise AssertionError("no request expected")

    with pytest.raises(AppError):
        await narrator(never).synthesize("  \n ", tmp_path / "a.wav")


def test_estimated_word_times_run_from_zero_in_order_and_longer_words_take_longer():
    starts = spread_words("a bbbbbbbb cc", 6.0)
    assert starts[0] == 0 and starts == sorted(starts) and starts[-1] < 6.0
    assert starts[2] - starts[1] > starts[1] - starts[0]
    assert spread_words("", 5.0) == []
