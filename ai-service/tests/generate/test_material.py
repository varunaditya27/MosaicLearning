import jsonschema
import pytest

from tests.conftest import events

ASK = {"concept_id": "ncert-cls7-science-photosynthesis", "grade": 7, "subject": "science", "output_language": "en"}


def generate(client, fmt, **extra):
    return client.post(f"/api/v1/generate/{fmt}", json={**ASK, **extra})


@pytest.mark.parametrize("fmt", ["explanation", "notes"])
def test_text_material(client, fmt):
    stream = events(generate(client, fmt))
    assert [e["event"] for e in stream] == ["curriculum.started", "curriculum.done", "content.started", "content.done",
                                            "review.started", "review.done", "result"]
    m = stream[-1]["data"]["materials"][0]
    assert m["format"] == fmt and m["grounded"] is True and m["concept_ids"] == [ASK["concept_id"]]
    assert m["body"]["sections"][0]["heading"] == "What it is" and m["citations"][0]["chunk_id"] == "fixture-chunk-1"


def test_quiz_keeps_only_valid_questions_in_the_contract_shape(client):
    body = events(generate(client, "quiz", question_count=4))[-1]["data"]["materials"][0]["body"]
    assert [q["type"] for q in body["questions"]] == ["mcq", "true_false", "short_answer"]
    assert body["questions"][1] == {"type": "true_false", "prompt": "Leaves are green.", "answer": True, "explanation": "Chlorophyll."}


def test_slides_are_held_to_the_contract_lengths(client):
    slide = events(generate(client, "slides"))[-1]["data"]["materials"][0]["body"]["slides"][0]
    assert len(slide["title"]) == 50 and len(slide["bullets"]) == 4
    assert slide["question"] == slide["answer"] == ""  # a question without an answer is dropped


def test_every_body_matches_the_contract_schema(client):
    import json
    from pathlib import Path
    schema = json.loads((Path(__file__).parents[3] / "contracts/schemas/generated-content.json").read_text()) \
        if (Path(__file__).parents[3] / "contracts").exists() else None
    if schema is None:
        pytest.skip("contracts/ is not in the image")
    for fmt in ("explanation", "notes", "quiz", "slides"):
        jsonschema.validate(events(generate(client, fmt))[-1]["data"], schema)


def test_unknown_concept_is_404_and_revision_is_accepted(client, llm):
    assert generate(client, "notes", concept_id="no-such-concept").status_code == 404
    r = generate(client, "notes", revision={"previous_body": {"title": "x", "sections": []}, "feedback": "Add an example."})
    assert events(r)[-1]["event"] == "result"
    assert generate(client, "quiz", question_count=50).status_code == 400
