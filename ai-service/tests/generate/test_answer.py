from __future__ import annotations

import asyncio

import pytest

from app.generate.stream import ndjson
from tests.conftest import FakeLLM, events

ASK = {"question": "Why are green leaves green? chlorophyll sunlight", "grade": 7, "subject": "science", "output_language": "en"}


def post(client, **extra):
    return client.post("/api/v1/generate/answer", json={**ASK, **extra})


def test_grounded_answer(client):
    stream = events(post(client))
    assert [e["seq"] for e in stream] == list(range(1, len(stream) + 1))
    assert [e["event"] for e in stream] == ["curriculum.started", "curriculum.done", "content.started", "content.done",
                                            "review.started", "review.done", "result"]
    m = stream[-1]["data"]["materials"][0]
    assert m["format"] == "answer" and m["grounded"] is True and m["body"]["declined"] is False
    assert m["citations"] == [{"source_id": "fixture-book-7", "title": "Example Science Book, Class 7",
                               "chapter": "Nutrition in Plants", "page_range": "1-2", "chunk_id": "fixture-chunk-1"}]
    assert "text" not in str(m["citations"])  # passage text never leaves the service


def test_declines_when_nothing_matches(client, llm):
    m = events(post(client, question="Who won the cricket world cup?"))[-1]["data"]["materials"][0]
    assert m["grounded"] is False and m["body"]["declined"] is True and "answer_md" not in m["body"]
    assert llm.calls == []  # no model call for a decline


def test_allow_ungrounded_gives_a_general_answer(client):
    m = events(post(client, question="Who won the cricket world cup?", allow_ungrounded=True))[-1]["data"]["materials"][0]
    assert m["grounded"] is False and m["body"]["declined"] is False and m["citations"] == []


def test_review_failure_retries_five_times_then_returns(client, llm):
    llm.scores = {k: 0.2 for k in llm.scores}
    stream = events(post(client))
    retries = [e for e in stream if e["event"] == "content.retry"]
    assert [e["attempt"] for e in retries] == [2, 3, 4, 5] and all(e["max_attempts"] == 5 for e in retries)
    m = stream[-1]["data"]["materials"][0]
    assert m["review"]["passed"] is False and m["review"]["attempts"] == 5


@pytest.mark.parametrize("extra", [{"surprise": 1}, {"history": [{"role": "user", "content": "x"}] * 7}, {"grade": 0}])
def test_bad_requests_are_400(client, extra):
    r = post(client, **extra)
    assert r.status_code == 400 and r.json()["code"] == "validation_failed"


def test_unknown_concept_is_404_before_the_stream(client):
    assert post(client, concept_id="no-such-concept").status_code == 404


async def test_heartbeat_during_silence_and_one_terminal_event():
    async def slow(emit):
        await asyncio.sleep(0.05)
        return {"materials": []}

    lines = [line async for line in ndjson(slow, heartbeat=0.01)]
    names = [eval(line)["event"] for line in lines]  # noqa: S307 - our own JSON
    assert "heartbeat" in names and names[-1] == "result" and names.count("result") == 1


async def test_failure_is_an_in_stream_error():
    async def broken(emit):
        raise RuntimeError("boom")

    lines = [line async for line in ndjson(broken)]
    assert b'"event": "error"' in lines[-1] and b'"internal_error"' in lines[-1]


def test_no_key_is_503(client):
    client.app.state.llm = None
    assert post(client).status_code == 503
    client.app.state.llm = FakeLLM()
