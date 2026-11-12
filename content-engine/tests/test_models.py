from __future__ import annotations

import copy

import pytest
from pydantic import ValidationError

from app.generate.models import QuizDraft, ScenePlan, check_latex
from app.llm.mock import _REPLIES


@pytest.mark.parametrize("src", [r"\frac{a}{b}", "x^2+y^2=z^2", r"H_2O(l) \to H_2O(g)", r"\sqrt{2}"])
def test_safe_latex_allowed(src):
    assert check_latex(src) == src


def test_arrow_with_label_is_allowed():
    assert check_latex(r"A \xrightarrow{heat} B")


def test_plan_prompt_states_the_limits_the_validator_enforces():
    from app.generate.prompts import build_prompt
    prompt = build_prompt("plan", "t", 6, "science", "en")
    assert "flow step labels at most 25" in prompt and "\\xrightarrow" in prompt


@pytest.mark.parametrize("src", [r"\input{/etc/passwd}", r"\write18{ls}", r"\def\x{1}", "", "a" * 200,
                                 r"\frac{a", "$(id)", r"\usepackage{x}", "x\x00y", r"\degree"])
def test_unsafe_latex_rejected(src):
    with pytest.raises(ValueError):
        check_latex(src)


def test_quiz_body_matches_contract_shapes():
    body = QuizDraft.model_validate(_REPLIES["QuizDraft"]).body()
    kinds = {q["type"]: q for q in body["questions"]}
    assert set(kinds["mcq"]) == {"type", "prompt", "options", "answer_index", "explanation"}
    assert set(kinds["true_false"]) == {"type", "prompt", "answer", "explanation"}
    assert set(kinds["short_answer"]) == {"type", "prompt", "answer", "explanation"}


@pytest.mark.parametrize("patch", [
    {"answer_index": 9}, {"options": ["only one"], "answer_index": 0}, {"options": ["a", "a"], "answer_index": 0},
])
def test_bad_mcq_rejected(patch):
    data = copy.deepcopy(_REPLIES["QuizDraft"])
    data["questions"][0].update(patch)
    with pytest.raises(ValidationError):
        QuizDraft.model_validate(data)


def test_short_answer_needs_answer():
    data = copy.deepcopy(_REPLIES["QuizDraft"])
    data["questions"][2]["answer_text"] = " "
    with pytest.raises(ValidationError):
        QuizDraft.model_validate(data)


@pytest.mark.parametrize("path,value", [
    (("scenes", 0, "items"), ["only one"]),
    (("scenes", 1, "items"), ["a" * 40, "b"]),
    (("scenes", 2, "equation"), r"\input{x}"),
    (("scenes", 3, "right_items"), []),
    (("scenes", 0, "narration"), "short"),
    (("scenes", 0, "heading"), "h" * 61),
])
def test_bad_scene_plan_rejected(path, value):
    data = copy.deepcopy(_REPLIES["ScenePlan"])
    node = data
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = value
    with pytest.raises(ValidationError):
        ScenePlan.model_validate(data)


def test_scene_plan_needs_3_to_8_scenes():
    data = copy.deepcopy(_REPLIES["ScenePlan"])
    data["scenes"] = data["scenes"][:2]
    with pytest.raises(ValidationError):
        ScenePlan.model_validate(data)
