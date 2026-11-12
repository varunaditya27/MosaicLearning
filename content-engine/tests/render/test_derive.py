import json

import pytest
from pydantic import TypeAdapter

from app.generate.models import MOLECULES, Scene
from app.render.video.derive import derive, graph_equation, graph_facts, molecule_facts, offspring, shells


def make(kind: str, **fields):
    return TypeAdapter(Scene).validate_python({"kind": kind, "heading": "h", "narration": "n" * 70, **fields})


@pytest.mark.parametrize("protons, expected", [(1, [1]), (2, [2]), (6, [2, 4]), (10, [2, 8]), (17, [2, 8, 7]), (20, [2, 8, 8, 2])])
def test_electron_shells_fill_2_8_8(protons, expected):
    assert shells(protons) == expected


def test_a_punnett_square_has_one_gene_from_each_parent_in_each_box():
    assert offspring("Tt", "Tt") == ["TT", "Tt", "Tt", "tt"]
    assert offspring("Tt", "tt") == ["Tt", "tt", "Tt", "tt"]  # each row is one gene of parent 2
    assert offspring("TT", "tt") == ["Tt", "Tt", "Tt", "Tt"]


@pytest.mark.parametrize("kind, a, b, text", [
    ("line", 2, 1, "y = 2x + 1"), ("line", -1, 0, "y = -x"), ("line", 0.5, -3, "y = 0.5x - 3"),
    ("parabola", 1, -2, "y = x^2 - 2"), ("sine", 2, 0, r"y = 2\sin x"), ("exponential", 1, 0, "y = 2^x"),
    ("exponential", 3, 1, r"y = 3\cdot 2^x + 1"),
])
def test_the_equation_is_written_the_way_a_student_would(kind, a, b, text):
    assert graph_equation(kind, a, b) == text


def test_graph_marks_are_computed_and_the_axes_contain_the_curve():
    facts = graph_facts(make("graph", graph="line", a=2.0, b=1.0, points=[0.0, 2.0]))
    assert facts["points"] == [{"x": 0.0, "y": 1.0}, {"x": 2.0, "y": 5.0}]
    (x_lo, x_hi, _), (y_lo, y_hi, step) = facts["x_range"], facts["y_range"]
    assert x_lo == -5 and x_hi == 5 and y_lo <= -9 and y_hi >= 11 and step > 0


def test_every_molecule_in_the_schema_is_in_the_catalog_with_a_name_per_atom():
    for name in MOLECULES:
        facts = molecule_facts(name)
        assert len(facts["names"]) == len(facts["atoms"]) >= 2
        assert all(0 <= i < len(facts["atoms"]) and 0 <= j < len(facts["atoms"]) and 1 <= order <= 3 for i, j, order in facts["bonds"])
    assert molecule_facts("water")["names"] == ["oxygen", "hydrogen", "hydrogen"]


def test_the_catalog_file_and_the_schema_list_the_same_molecules():
    from pathlib import Path
    import app.render.video.derive as module

    catalog = json.loads((Path(module.__file__).resolve().parents[2] / "assets" / "molecules.json").read_text())
    assert set(catalog) == set(MOLECULES)


def test_scenes_without_extra_facts_derive_nothing():
    assert derive(make("bullets", items=["a", "b"])) == {}


def test_glass_bends_the_ray_toward_the_normal_by_snells_law():
    from app.render.video.derive import refracted_angle
    assert refracted_angle(30) == 19 and refracted_angle(45) == 28 and refracted_angle(70) == 39


def test_probability_paths_multiply_along_the_branches():
    from app.render.video.derive import probability_paths
    two = make("probability", stage1=[{"name": "heads", "chance": "1/2"}, {"name": "tails", "chance": "1/2"}],
               stage2=[{"name": "odd", "chance": "1/3"}, {"name": "even", "chance": "2/3"}])
    assert [(p["names"], p["chance"]) for p in probability_paths(two)] == [
        (["heads", "odd"], "1/6"), (["heads", "even"], "1/3"), (["tails", "odd"], "1/6"), (["tails", "even"], "1/3")]
    one = make("probability", stage1=[{"name": "red", "chance": "1/4"}, {"name": "blue", "chance": "3/4"}], stage2=[])
    assert [p["chance"] for p in probability_paths(one)] == ["1/4", "3/4"]
