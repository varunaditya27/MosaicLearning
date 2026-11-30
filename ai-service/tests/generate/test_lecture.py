"""/generate/lecture-materials with the fixture retriever (invented data) and a fake language model."""

import pytest

from tests.conftest import events

LECTURE = ("Today we talk about photosynthesis. Green leaves have chlorophyll, and with sunlight, water and carbon "
           "dioxide the plant makes its own food. That is photosynthesis.")
ASK = {"transcript_text": LECTURE, "grade": 7, "subject": "science", "output_language": "en"}


def post(client, **extra):
    return client.post("/api/v1/generate/lecture-materials", json={**ASK, "formats": ["notes", "quiz"], **extra})


def test_one_grounded_material_per_format_in_order(client):
    stream = events(post(client))
    assert stream[0]["event"] == "curriculum.started" and stream[1]["event"] == "curriculum.done"
    per_material = [(e["event"], e.get("material_index")) for e in stream[2:-1]]
    assert per_material[0] == ("content.started", 0) and per_material[-1] == ("review.done", 1)
    materials = stream[-1]["data"]["materials"]
    assert [m["format"] for m in materials] == ["notes", "quiz"]
    assert all(m["grounded"] for m in materials)
    assert "ncert-cls7-science-photosynthesis" in materials[0]["concept_ids"]
    assert materials[0]["citations"][0]["chunk_id"] == "fixture-chunk-1"


def test_a_lecture_the_textbook_does_not_cover_is_ungrounded(client):
    material = events(post(client, transcript_text="We practised long division with remainders.", formats=["notes"]))[-1]["data"]["materials"][0]
    assert material["grounded"] is False and material["concept_ids"] == [] and material["citations"] == []


def test_a_revision_keeps_the_concepts_it_is_given(client):
    revision = {"previous_body": {"title": "x", "sections": []}, "feedback": "Add an example.",
                "concept_ids": ["ncert-cls7-science-chlorophyll"]}
    material = events(post(client, formats=["notes"], revision=revision))[-1]["data"]["materials"][0]
    assert material["concept_ids"] == ["ncert-cls7-science-chlorophyll"]


@pytest.mark.parametrize("extra", [
    {"formats": ["notes", "notes"]},
    {"formats": []},
    {"formats": ["notes", "quiz"], "revision": {"previous_body": {}, "feedback": "x"}},
    {"formats": ["video"]},
])
def test_bad_requests_are_400(client, extra):
    assert post(client, **extra).status_code == 400
