from pydantic import TypeAdapter

from app.generate.models import Scene
from app.render.video.cues import fill_gaps, match_times, part_labels, plan_cues, word_times

NARRATION = "This scene explains one single idea slowly and clearly, so that the picture and the voice work together."
TEXT = "The heart has four chambers. The right atrium receives blood, then the right ventricle pumps it to the lungs."


def test_a_label_is_matched_to_the_moment_it_is_spoken():
    words = TEXT.split()
    times = [float(i) for i in range(len(words))]
    got = match_times(["Right Atrium", "Right Ventricle", "Lungs", "Brain"], TEXT, times)
    assert got == [6.0, 12.0, 18.0, None]


def test_a_second_identical_label_falls_back_to_its_head_word():
    times = [float(i) for i in range(len(TEXT.split()))]
    assert match_times(["right atrium", "right atrium"], TEXT, times) == [6.0, 7.0]


def test_irregular_plurals_match():
    from app.render.video.cues import _same
    assert _same("atrium", "atria") and _same("ventricle", "ventricle") and not _same("left", "right")


def test_labels_whose_group_is_named_once_appear_together_when_it_is_spoken():
    text = "The two upper chambers are called atria. The two lower chambers are the ventricles, which push blood out."
    times = [float(i) for i in range(len(text.split()))]
    got = match_times(["Right Atrium", "Left Atrium", "Right Ventricle", "Left Ventricle"], text, times)
    assert got == [6.0, 6.35, 13.0, 13.35]


def test_plurals_match():
    assert match_times(["Chamber"], TEXT, [float(i) for i in range(len(TEXT.split()))]) == [4.0]


def test_word_times_follow_the_text_and_spread_when_the_voice_says_a_different_number_of_words():
    assert word_times("a b c", [4.0, 5.0, 6.0]) == [4.0, 5.0, 6.0]
    assert word_times("a b c d e", [0.0, 1.0, 2.0]) == [0.0, 0.0, 1.0, 2.0, 2.0]
    assert word_times("a b", []) == []


def test_unmatched_parts_are_spread_between_their_neighbours():
    got = fill_gaps([2.0, None, None, 8.0], hold=20.0)
    assert got[0] == 2.0 and got[3] == 8.0 and 2.0 < got[1] < got[2] < 8.0


def test_every_cue_stays_inside_the_scene():
    got = fill_gaps([0.0, None, 99.0], hold=10.0)
    assert min(got) >= 0.9 and max(got) <= 10.0 - 1.3


def test_with_no_word_times_the_parts_are_spread_evenly():
    scene = TypeAdapter(Scene).validate_python(
        {"kind": "bullets", "heading": "h", "narration": NARRATION, "items": ["one", "two", "three"]})
    got = plan_cues(scene, [], 12.0)
    assert len(got) == 3 and got == sorted(got) and got[0] >= 0.9


def labels_of(kind: str, **fields) -> list[str]:
    scene = TypeAdapter(Scene).validate_python({"kind": kind, "heading": "h", "narration": NARRATION, **fields})
    return part_labels(scene)


def test_each_scene_kind_lists_its_parts_in_reveal_order():
    assert labels_of("bullets", items=["a b", "c d"]) == ["a b", "c d"]
    assert labels_of("flow", steps=["Seed", "Sprout"], icons=[]) == ["Seed", "Sprout"]
    assert labels_of("equation", equation="F = m a", captions=["F is force"]) == ["F is force"]
    assert labels_of("compare", left_title="Liquid", left_items=["Flows"], right_title="Gas",
                     right_items=["Spreads out"]) == ["Liquid", "Flows", "Gas", "Spreads out"]
    assert labels_of("steps", lines=["a = 1", "b = 2"], notes=["First", "Second"]) == ["First", "Second"]
    assert labels_of("steps", lines=["a = 1", "b = 2"], notes=[]) == ["a = 1", "b = 2"]
    assert labels_of("fractions", fractions=["1/2", "2/4"], style="bar") == ["1/2", "2/4"]
    assert labels_of("numberline", start=0.0, end=1.0, points=[0.25, 0.5], labels=[]) == ["0.25", "0.5"]
    assert labels_of("numberline", start=0.0, end=1.0, points=[0.25], labels=["a quarter"]) == ["a quarter"]
    assert labels_of("chart", style="bar", labels=["June", "July"], values=[1.0, 2.0], unit="") == ["June", "July"]
    assert labels_of("shape", shape="right_triangle", labels=["4 cm", "3 cm", "5 cm"], caption="c") == ["4 cm", "3 cm", "5 cm", "c"]
    assert labels_of("shape", shape="circle", labels=["r"], caption="") == ["r"]
    assert labels_of("forces", object="Book", forces=[{"label": "Push", "direction": "right", "size": 3}]) == ["Push"]
    assert labels_of("cycle", center="c", stages=["A", "B", "C"], icons=[]) == ["A", "B", "C"]
    assert labels_of("diagram", center="c", center_icon="none", parts=["X", "Y"], icons=[]) == ["X", "Y"]
    assert labels_of("timeline", events=["1590: Galileo", "1687: Newton"]) == ["1590: Galileo", "1687: Newton"]


def test_word_starts_split_the_phoneme_stream_at_spaces():
    from types import SimpleNamespace as T
    from app.render.video.tts import word_starts

    stream = [T(phoneme="h", start=0.1), T(phoneme="i", start=0.2), T(phoneme=",", start=0.3), T(phoneme=" ", start=0.35),
              T(phoneme="ð", start=0.4), T(phoneme="ə", start=0.5), T(phoneme=" ", start=0.6), T(phoneme=".", start=0.7),
              T(phoneme=" ", start=0.8), T(phoneme="ˈ", start=0.9), T(phoneme="o", start=1.0)]
    assert word_starts(stream) == [0.1, 0.4, 0.9]


def test_the_new_subject_scenes_list_their_parts_in_reveal_order():
    sp = lambda f, n: {"formula": f, "name": n}  # noqa: E731
    assert labels_of("reaction", reactants=[sp("2H_2", "hydrogen"), sp("O_2", "oxygen")], products=[sp("2H_2O", "water")],
                     condition="heat") == ["hydrogen", "oxygen", "water"]
    assert labels_of("atom", name="Carbon", symbol="C", protons=6, neutrons=6) == ["nucleus", "first shell", "second shell"]
    assert labels_of("molecule", molecule="water") == ["oxygen", "hydrogen", "hydrogen"]
    assert labels_of("cell", cell="plant", labels=["cell_wall", "nucleus"]) == ["cell wall", "nucleus"]
    assert labels_of("punnett", parent1="Tt", parent2="Tt", caption="3 tall : 1 short") == ["TT", "Tt", "Tt", "tt", "3 tall : 1 short"]
    assert labels_of("punnett", parent1="Tt", parent2="Tt", caption="") == ["TT", "Tt", "Tt", "tt"]
    assert labels_of("circuit", circuit="simple", labels=["Battery", "Bulb"]) == ["Battery", "Bulb"]
    assert labels_of("wave", wave="transverse", marks=["crest", "trough"]) == ["crest", "trough"]
    assert labels_of("graph", graph="line", a=2.0, b=1.0, points=[2.0]) == ["2 5"]


def test_a_graph_point_is_cued_when_its_numbers_are_spoken():
    text = "When x is 2, the value of y is 5, and that is our second point."
    times = [float(i) for i in range(len(text.split()))]
    assert match_times(["2 5"], text, times) == [3.0]


def test_the_last_scene_types_list_their_parts_in_reveal_order():
    assert labels_of("rays", rays="refraction", angle=40, marks=["incident ray", "normal"]) == ["incident ray", "normal"]
    assert labels_of("solid", solid="cylinder", labels=["3 cm", "8 cm"], caption="V = pi r^2 h") == ["3 cm", "8 cm", "V = pi r^2 h"]
    two = labels_of("probability", stage1=[{"name": "heads", "chance": "1/2"}, {"name": "tails", "chance": "1/2"}],
                    stage2=[{"name": "heads", "chance": "1/2"}, {"name": "tails", "chance": "1/2"}])
    assert two == ["heads", "tails", "heads heads", "heads tails", "tails heads", "tails tails"]
    assert labels_of("probability", stage1=[{"name": "red", "chance": "1/4"}, {"name": "blue", "chance": "3/4"}], stage2=[]) == ["red", "blue"]
    assert labels_of("table", columns=["A", "B"], rows=[["Ice", "solid"], ["Water", "liquid"]]) == ["Ice", "Water"]
    assert labels_of("particles", states=["solid", "gas"], notes=[]) == ["solid", "gas"]
    assert labels_of("pyramid", levels=["Plants", "Herbivores"], amounts=[]) == ["Plants", "Herbivores"]
