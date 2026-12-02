"""Notes and explanation must differ in shape, and a video plan must not draw pictures the lecture never mentions."""
import copy

import pytest
from pydantic import ValidationError

from app.generate.models import ExplanationDraft, NotesDraft, ScenePlan
from app.generate.pipeline import plan_problems
from app.llm.mock import _REPLIES


def notes() -> dict:
    return copy.deepcopy(_REPLIES["NotesDraft"])


def explanation() -> dict:
    return copy.deepcopy(_REPLIES["ExplanationDraft"])


def plan() -> ScenePlan:
    return ScenePlan.model_validate(copy.deepcopy(_REPLIES["ScenePlan"]))


def test_the_mock_replies_are_valid():
    NotesDraft.model_validate(notes())
    ExplanationDraft.model_validate(explanation())


def test_notes_must_open_with_key_terms():
    data = notes()
    data["sections"][0]["body_md"] = "- some fact\n- another fact\n- a third fact"
    with pytest.raises(ValidationError, match="key terms"):
        NotesDraft.model_validate(data)


def test_notes_must_end_with_three_to_five_facts_to_remember():
    data = notes()
    data["sections"][-1]["body_md"] = "- only one fact\n- and another"
    with pytest.raises(ValidationError, match="to remember"):
        NotesDraft.model_validate(data)


def test_notes_are_bullets_not_paragraphs():
    data = notes()
    data["sections"][1]["body_md"] = "The Sun heats water in oceans and lakes and the water turns into vapour that rises into the sky."
    with pytest.raises(ValidationError, match="bullet"):
        NotesDraft.model_validate(data)


def test_a_notes_bullet_is_one_short_line():
    data = notes()
    data["sections"][1]["body_md"] = "- " + "word " * 30 + "\n- another"
    with pytest.raises(ValidationError, match="28 words"):
        NotesDraft.model_validate(data)


def test_an_explanation_needs_an_everyday_comparison():
    data = explanation()
    for section in data["sections"]:
        section["body_md"] = "\n".join(line.lstrip("> ") for line in section["body_md"].splitlines())
    with pytest.raises(ValidationError, match="comparison"):
        ExplanationDraft.model_validate(data)


def test_an_explanation_needs_a_worked_example_of_numbered_steps():
    data = explanation()
    for section in data["sections"]:
        section["body_md"] = "\n".join(line.split(". ", 1)[-1] if line[:2] in ("1.", "2.", "3.", "4.") else line
                                       for line in section["body_md"].splitlines())
    with pytest.raises(ValidationError, match="worked example"):
        ExplanationDraft.model_validate(data)


def test_an_explanation_needs_common_mistakes_as_bullets():
    data = explanation()
    for section in data["sections"]:
        section["body_md"] = section["body_md"].replace("- ", "")
    with pytest.raises(ValidationError, match="mistakes"):
        ExplanationDraft.model_validate(data)


def test_an_explanation_ends_with_one_sentence():
    data = explanation()
    data["sections"][-1]["body_md"] = "First sentence.\n\nSecond paragraph."
    with pytest.raises(ValidationError, match="single sentence"):
        ExplanationDraft.model_validate(data)


def test_a_plan_of_related_pictures_has_no_problems():
    assert plan_problems(plan(), "science", "the water cycle: evaporation, condensation and rain; a chart of rainfall", "en") == []


def test_a_picture_the_lecture_never_mentions_is_a_problem_in_a_science_lesson():
    p = plan()
    p.scenes[2].kind = "graph"  # the plan's third scene stands in for a graph the model drew from nowhere
    assert any("graph" in problem for problem in plan_problems(p, "science", "plants make food", "en"))
    assert not plan_problems(p, "maths", "plants make food", "en")
    assert not any("graph" in problem for problem in plan_problems(p, "science", "we plot a graph of growth", "en"))


def test_the_same_picture_twice_in_a_row_is_a_problem():
    p = plan()
    p.scenes[1] = p.scenes[0]
    assert any("vary" in problem for problem in plan_problems(p, "science", "the water cycle", "en"))


def test_the_narration_length_limit_scales_with_the_language():
    short = plan()
    for s in short.scenes:
        s.narration = "word " * 20
    assert any("between 137 and 369" in x for x in plan_problems(short, "science", "x", "kn"))
    assert any("between 260 and 700" in x for x in plan_problems(short, "science", "x", "en"))
    in_range = plan()
    for s in in_range.scenes:
        s.narration = "word " * (200 // len(in_range.scenes) + 1)
    assert not any("narration has" in x for x in plan_problems(in_range, "science", "x", "kn"))
    assert any("narration has" in x for x in plan_problems(in_range, "science", "x", "en"))
