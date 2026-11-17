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
    assert "narration 45 to 70 words per scene (never over 440 characters)" in prompt and "350 to 600 words" in prompt
    assert "\\xrightarrow" in prompt
    for kind in ("cycle", "diagram", "steps", "fractions", "numberline", "chart", "forces", "shape", "timeline"):
        assert f"{kind} (" in prompt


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


def plan(**scene_changes):
    data = copy.deepcopy(_REPLIES["ScenePlan"])
    for index, changes in scene_changes.items():
        data["scenes"][int(index.removeprefix("s"))].update(changes)
    return data


def test_the_mock_plan_is_valid_and_keeps_each_scene_kind():
    kinds = [s.kind for s in ScenePlan.model_validate(_REPLIES["ScenePlan"]).scenes]
    assert kinds == ["cycle", "diagram", "chart", "equation", "compare", "bullets"]


@pytest.mark.parametrize("changes", [
    {"s0": {"stages": ["a", "b"]}},                                   # a cycle needs 3 to 6 stages
    {"s1": {"parts": ["only one"]}},
    {"s2": {"values": [0.0, 0.0, 0.0, 0.0]}},                         # nothing to draw
    {"s2": {"style": "pie"}},
    {"s3": {"equation": r"\input{x}"}},
    {"s4": {"right_items": []}},
    {"s5": {"items": ["only one"]}},
    {"s0": {"narration": "short"}},                                   # too short to repair
    {"s0": {"kind": "hologram"}},
])
def test_invalid_scenes_are_rejected(changes):
    with pytest.raises(ValidationError):
        ScenePlan.model_validate(plan(**changes))


def scene_at(index: int, scene: dict) -> dict:
    data = plan()
    base = {"heading": "A scene", "narration": data["scenes"][index]["narration"]}  # keeps the plan's word count realistic
    data["scenes"][index] = {**base, **scene}
    return data


@pytest.mark.parametrize("scene", [
    {"kind": "steps", "lines": [r"\frac{3}{4} \times 12"], "notes": []},                  # one line is not steps
    {"kind": "steps", "lines": [r"\input{x}", "y"], "notes": []},                           # unsafe LaTeX
    {"kind": "fractions", "fractions": ["3/4", "5/4"], "style": "bar"},
    {"kind": "fractions", "fractions": ["1/20"], "style": "pie"},
    {"kind": "numberline", "start": 5.0, "end": 1.0, "points": [], "labels": []},
    {"kind": "shape", "shape": "circle", "labels": [], "caption": ""},                      # circle needs a radius label
    {"kind": "timeline", "events": ["one", "two"]},
    {"kind": "forces", "object": "Book", "forces": []},
])
def test_each_new_kind_still_rejects_what_cannot_be_repaired(scene):
    if scene["kind"] == "steps" and "frac" in scene["lines"][0]:
        ScenePlan.model_validate(scene_at(1, scene))  # becomes an equation scene instead
        return
    with pytest.raises(ValidationError):
        ScenePlan.model_validate(scene_at(1, scene))


@pytest.mark.parametrize("scene", [
    {"kind": "steps", "lines": ["x", "y"], "notes": ["only one note"]},
    {"kind": "numberline", "start": 0.0, "end": 1.0, "points": [2.0], "labels": []},
    {"kind": "forces", "object": "Book", "forces": [{"label": "a", "direction": "left", "size": 9}]},
    {"kind": "shape", "shape": "circle", "labels": ["r", "extra"], "caption": ""},
    {"kind": "heading-too-long", "heading": "h" * 80},
])
def test_each_new_kind_repairs_what_can_be_repaired(scene):
    if scene["kind"] == "heading-too-long":
        data = plan(s0={"heading": scene["heading"]})
        assert len(ScenePlan.model_validate(data).scenes[0].heading) <= 50
        return
    ScenePlan.model_validate(scene_at(1, scene))


def test_a_plan_needs_6_to_14_scenes_and_at_most_2_recaps():
    with pytest.raises(ValidationError):
        ScenePlan.model_validate(plan() | {"scenes": plan()["scenes"][:4]})
    recap = copy.deepcopy(_REPLIES["ScenePlan"]["scenes"][-1])
    data = plan()
    data["scenes"] += [recap, recap]
    with pytest.raises(ValidationError, match="at most 2 bullets"):
        ScenePlan.model_validate(data)


def test_the_narration_length_decides_the_video_length():
    data = plan()
    for scene in data["scenes"]:
        scene["narration"] = scene["narration"][:70]
    with pytest.raises(ValidationError, match="words"):
        ScenePlan.model_validate(data)


def test_a_wrong_icon_name_is_corrected_to_the_closest_real_icon_or_none():
    plan_data = plan(s0={"icons": ["Sun", "clouds", "completely-unknown", "droplets"]})
    result = ScenePlan.model_validate(plan_data).scenes[0]
    assert result.icons == ["sun", "cloud", "none", "droplet"]


def test_small_overruns_are_repaired_not_rejected():
    long_label = "A label that is far longer than a diagram part is allowed to be"
    data = plan(s1={"parts": [long_label, "Rivers", "Clouds", "Groundwater", "a", "b", "extra one", "extra two"]},
                s0={"stages": ["Evaporation", "Condensation", "Precipitation", "Collection"], "icons": ["sun"]},
                s2={"labels": ["a", "b", "c", "d"], "values": [1.0, 2.0, 3.0, 4.0, 5.0]})
    scenes = ScenePlan.model_validate(data).scenes
    assert len(scenes[1].parts) == 6 and len(scenes[1].parts[0]) <= 40 and scenes[1].parts[0].endswith("…")
    assert scenes[0].icons == ["sun", "none", "none", "none"]          # padded to one icon per stage
    assert scenes[2].values == [1.0, 2.0, 3.0, 4.0]                    # cut to one value per label


def test_a_single_line_of_steps_becomes_an_equation_scene():
    data = plan()
    data["scenes"][3] = {"kind": "steps", "heading": "One line", "narration": data["scenes"][3]["narration"],
                         "lines": [r"F = m \cdot a"], "notes": ["Newton"]}
    assert ScenePlan.model_validate(data).scenes[3].kind == "equation"


def test_a_number_line_point_outside_the_line_widens_the_line():
    data = plan()
    data["scenes"][3] = {"kind": "numberline", "heading": "Line", "narration": data["scenes"][3]["narration"],
                         "start": 0.0, "end": 1.0, "points": [0.5, 1.5], "labels": []}
    scene = ScenePlan.model_validate(data).scenes[3]
    assert scene.end == 1.5 and scene.labels == []


def test_forces_in_the_same_direction_keep_only_the_first():
    data = plan()
    forces = [{"label": "Push", "direction": "right", "size": 2}, {"label": "Pull", "direction": "right", "size": 9},
              {"label": "Friction", "direction": "left", "size": 1}]
    data["scenes"][3] = {"kind": "forces", "heading": "Forces", "narration": data["scenes"][3]["narration"],
                         "object": "Box", "forces": forces}
    assert [f.label for f in ScenePlan.model_validate(data).scenes[3].forces] == ["Push", "Friction"]


SP = {"formula": "2H_2", "name": "hydrogen"}
SUBJECT_SCENES = [
    {"kind": "reaction", "reactants": [SP, {"formula": "O_2", "name": "oxygen"}], "products": [{"formula": "2H_2O", "name": "water"}], "condition": "heat"},
    {"kind": "atom", "name": "Carbon", "symbol": "C", "protons": 6, "neutrons": 6},
    {"kind": "molecule", "molecule": "water"},
    {"kind": "cell", "cell": "plant", "labels": ["cell_wall", "nucleus", "chloroplast"]},
    {"kind": "punnett", "parent1": "Tt", "parent2": "Tt", "caption": "3 tall : 1 short"},
    {"kind": "circuit", "circuit": "series", "labels": ["Battery 6 V", "Bulb 1", "Bulb 2"]},
    {"kind": "wave", "wave": "transverse", "marks": ["crest", "wavelength"]},
    {"kind": "graph", "graph": "parabola", "a": 1.0, "b": -2.0, "points": [-2.0, 2.0]},
    {"kind": "rays", "rays": "reflection", "angle": 40, "marks": ["incident ray", "normal", "angle of reflection"]},
    {"kind": "solid", "solid": "cuboid", "labels": ["5 cm", "4 cm", "3 cm"], "caption": "V = l x w x h"},
    {"kind": "probability", "stage1": [{"name": "heads", "chance": "1/2"}, {"name": "tails", "chance": "1/2"}],
     "stage2": [{"name": "heads", "chance": "1/2"}, {"name": "tails", "chance": "1/2"}]},
    {"kind": "table", "columns": ["State", "Particles"], "rows": [["Solid", "Fixed"], ["Liquid", "Slide"]]},
    {"kind": "particles", "states": ["solid", "gas"], "notes": ["Fixed shape", "Spreads out"]},
    {"kind": "pyramid", "levels": ["Plants", "Herbivores", "Carnivores"], "amounts": ["100%", "10%", "1%"]},
]


@pytest.mark.parametrize("scene", SUBJECT_SCENES, ids=[s["kind"] for s in SUBJECT_SCENES])
def test_each_subject_scene_is_accepted(scene):
    ScenePlan.model_validate(scene_at(1, scene))


@pytest.mark.parametrize("scene", [
    {"kind": "reaction", "reactants": [{"formula": "h2o", "name": "water"}], "products": [SP], "condition": ""},   # not a formula
    {"kind": "reaction", "reactants": [], "products": [SP], "condition": ""},
    {"kind": "atom", "name": "Iron", "symbol": "Fe", "protons": 26, "neutrons": 30},                              # beyond the first 20
    {"kind": "cell", "cell": "animal", "labels": ["cell_wall", "chloroplast"]},                                     # animal cells have neither
    {"kind": "punnett", "parent1": "Tt", "parent2": "Rr", "caption": ""},                                           # different genes
    {"kind": "punnett", "parent1": "T", "parent2": "Tt", "caption": ""},
    {"kind": "circuit", "circuit": "parallel", "labels": ["Battery"]},
    {"kind": "wave", "wave": "longitudinal", "marks": ["crest"]},                                                   # only transverse waves have crests
    {"kind": "graph", "graph": "line", "a": 0.0, "b": 1.0, "points": []},                                          # a flat line is not a line graph
    {"kind": "rays", "rays": "reflection", "angle": 40, "marks": ["focus"]},                                       # no focus on a mirror
    {"kind": "solid", "solid": "cylinder", "labels": ["3 cm"], "caption": ""},                                      # a cylinder needs two measurements
    {"kind": "probability", "stage1": [{"name": "a", "chance": "1/2"}, {"name": "b", "chance": "1/3"}], "stage2": []},  # does not add up to 1
    {"kind": "table", "columns": ["A", "B"], "rows": [["1"]]},                                                    # a row is too short, one row only
    {"kind": "pyramid", "levels": ["Only one"], "amounts": []},
])
def test_each_subject_scene_rejects_what_cannot_be_repaired(scene):
    with pytest.raises(ValidationError):
        ScenePlan.model_validate(scene_at(1, scene))


@pytest.mark.parametrize(("graph", "points", "expected"), [
    ("line", [-6, -5, 5, 6], [-5, 5]),
    ("parabola", [-5, -4, 4, 9], [-4, 4]),
    ("sine", [-7, -6.5, 6.5, 7], [-6.5, 6.5]),
    ("exponential", [-4, -3, 4, 5], [-3, 4]),
    ("parabola", [9], []),
    ("line", [-5, -2, 0, 2, 5], [-5, -2, 0]),
])
def test_graph_discards_out_of_range_and_extra_points(graph, points, expected):
    scene = {"kind": "graph", "graph": graph, "a": 1.0, "b": 0.0, "points": points}
    assert ScenePlan.model_validate(scene_at(1, scene)).scenes[1].points == expected


def test_subject_scenes_repair_what_is_safe_to_repair():
    from pydantic import TypeAdapter
    from app.generate.models import Scene, coerce_scene

    adapter = TypeAdapter(Scene)
    cell = coerce_scene(adapter.validate_python({"kind": "cell", "heading": "h", "narration": "n", "cell": "animal",
                                                 "labels": ["nucleus", "cell_wall", "nucleus", "mitochondria"]}))
    assert cell.labels == ["nucleus", "mitochondria"]  # the wall is dropped for an animal, the repeat too
    punnett = coerce_scene(adapter.validate_python({"kind": "punnett", "heading": "h", "narration": "n", "parent1": "tT",
                                                    "parent2": "Tt", "caption": ""}))
    assert punnett.parent1 == "Tt"
    wave = coerce_scene(adapter.validate_python({"kind": "wave", "heading": "h", "narration": "n", "wave": "longitudinal",
                                                 "marks": ["crest", "compression"]}))
    assert wave.marks == ["compression"]
    particles = coerce_scene(adapter.validate_python({"kind": "particles", "heading": "h", "narration": "n", "states": ["solid", "solid", "gas"],
                                                      "notes": ["a", "b", "c"]}))
    assert particles.states == ["solid", "gas"] and particles.notes == ["a", "b"]
