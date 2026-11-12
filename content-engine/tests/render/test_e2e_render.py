"""Real Kokoro + Manim + ffmpeg. Slow (about 30 s), so it only runs with RUN_E2E=1."""
from __future__ import annotations

import os
import subprocess

import pytest

from app.generate.models import ScenePlan
from app.llm.mock import _REPLIES
from app.render.video.tts import Narrator
from app.render.video import render_video

pytestmark = pytest.mark.skipif(os.environ.get("RUN_E2E") != "1", reason="set RUN_E2E=1 to run")


def probe(path, entries: str) -> list[float]:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", entries, "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout.split()
    return [float(x) for x in out]


async def test_real_render_is_in_sync(settings, tmp_path):
    plan = ScenePlan.model_validate(_REPLIES["ScenePlan"])
    narrator = Narrator(settings.kokoro_model_path, settings.kokoro_voices_path, "af_heart", 1.0)

    async def stage(_): pass

    result = await render_video(plan, narrator, tmp_path, settings, stage)
    assert result["animation"].stat().st_size > 10_000
    assert result["poster"].read_bytes()[:3] == b"\xff\xd8\xff"  # a real JPEG
    video = probe(result["narrated_video"], "stream=duration")  # video then audio stream
    assert len(video) == 2 and abs(video[0] - video[1]) < 0.1
    assert abs(result["duration_seconds"] - video[0]) < 0.2
    loudness = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(result["narrated_video"]), "-af", "volumedetect",
                               "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr
    mean = float(loudness.split("mean_volume:")[1].split("dB")[0])
    peak = float(loudness.split("max_volume:")[1].split("dB")[0])
    assert mean > -22 and peak < -0.5, f"narration not audible or clipped: mean {mean} dB, peak {peak} dB"
    codecs = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name", "-of", "csv=p=0",
                             str(result["narrated_video"])], capture_output=True, text=True).stdout.split()
    assert codecs == ["h264", "mp3"]  # MP3 audio plays everywhere, including editors that cannot decode AAC
    silent = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0",
                             str(result["animation"])], capture_output=True, text=True).stdout.split()
    assert silent == ["video"]  # the animation is the silent variant, on purpose
    spoken = sum(probe(tmp_path / f"scene{i}.wav", "format=duration")[0] for i in range(4))
    assert video[0] > spoken  # every scene is at least as long as its narration


NARRATION = "This scene explains one single idea slowly and clearly, so that the picture on the screen and the voice of the narrator work together well."


def scene(kind: str, heading: str, **fields) -> dict:
    return {"kind": kind, "heading": heading, "narration": NARRATION, **fields}


ALL_KINDS = [
    scene("cycle", "The water cycle", center="Water cycle", stages=["Evaporation", "Condensation", "Rain", "Collection"],
          icons=["sun", "cloud", "cloud-rain", "droplet"]),
    scene("diagram", "Parts of a plant", center="Plant", center_icon="plant", parts=["Flower", "Leaf", "Stem", "Roots"],
          icons=["flower", "leaf", "tree", "droplet"]),
    scene("flow", "From seed to plant", steps=["Seed", "Sprout", "Plant"], icons=["none", "plant", "tree"]),
    scene("steps", "Three quarters of twelve", lines=[r"\frac{3}{4} \times 12", r"12 \div 4 = 3", r"3 \times 3 = 9"],
          notes=["Start", "One quarter", "Three of them"]),
    scene("equation", "Newton's second law", equation=r"F = m \cdot a", captions=["F is force", "m is mass"]),
    scene("fractions", "Equal fractions", fractions=["1/2", "2/4", "4/8"], style="bar"),
    scene("fractions", "Three quarters", fractions=["3/4", "1/4"], style="pie"),
    scene("numberline", "Fractions on a line", start=0.0, end=1.0, points=[0.25, 0.5, 0.75], labels=["1/4", "1/2", "3/4"]),
    scene("chart", "Rainfall by month", style="bar", labels=["June", "July", "August"], values=[120.0, 210.0, 180.0], unit="mm"),
    scene("chart", "Temperature", style="line", labels=["6am", "12pm", "6pm"], values=[14.0, 26.0, 21.0], unit="degrees"),
    scene("forces", "Balanced forces", object="Book", forces=[{"label": "Push 20 N", "direction": "right", "size": 3},
                                                              {"label": "Friction", "direction": "left", "size": 3}]),
    scene("shape", "A right triangle", shape="right_triangle", labels=["4 cm", "3 cm", "5 cm"], caption="a2 + b2 = c2"),
    scene("timeline", "Ideas about motion", events=["1590: Galileo", "1687: Newton", "1905: Einstein"]),
    scene("reaction", "Burning hydrogen", reactants=[{"formula": "2H_2", "name": "hydrogen"}, {"formula": "O_2", "name": "oxygen"}],
          products=[{"formula": "2H_2O", "name": "water"}], condition="heat"),
    scene("atom", "A carbon atom", name="Carbon", symbol="C", protons=6, neutrons=6),
    scene("molecule", "Methane", molecule="methane"),
    scene("cell", "A plant cell", cell="plant", labels=["cell_wall", "nucleus", "chloroplast", "vacuole"]),
    scene("cell", "An animal cell", cell="animal", labels=["cell_membrane", "nucleus", "mitochondria"]),
    scene("punnett", "Two tall plants", parent1="Tt", parent2="Tt", caption="3 tall : 1 short"),
    scene("circuit", "A parallel circuit", circuit="parallel", labels=["Battery 6 V", "Bulb 1", "Bulb 2"]),
    scene("wave", "A transverse wave", wave="transverse", marks=["crest", "trough", "amplitude", "wavelength"]),
    scene("wave", "Sound", wave="longitudinal", marks=["compression", "rarefaction", "wavelength"]),
    scene("graph", "A parabola", graph="parabola", a=1.0, b=-2.0, points=[-2.0, 2.0]),
    scene("rays", "Reflection", rays="reflection", angle=40, marks=["incident ray", "reflected ray", "normal", "angle of incidence", "angle of reflection"]),
    scene("rays", "Refraction", rays="refraction", angle=45, marks=["incident ray", "refracted ray", "normal", "angle of refraction"]),
    scene("rays", "A convex lens", rays="convex_lens", angle=30, marks=["principal axis", "focus", "parallel rays", "refracted rays"]),
    scene("rays", "A concave lens", rays="concave_lens", angle=30, marks=["principal axis", "focus", "parallel rays", "diverging rays"]),
    scene("solid", "A cuboid", solid="cuboid", labels=["5 cm", "4 cm", "3 cm"], caption="V = l x w x h"),
    scene("solid", "A cylinder", solid="cylinder", labels=["r = 7 cm", "h = 10 cm"], caption="V = pi r^2 h"),
    scene("solid", "A cone", solid="cone", labels=["r = 3 cm", "h = 4 cm"], caption=""),
    scene("solid", "A sphere", solid="sphere", labels=["r = 5 cm"], caption="V = 4/3 pi r^3"),
    scene("probability", "Two coin tosses", stage1=[{"name": "heads", "chance": "1/2"}, {"name": "tails", "chance": "1/2"}],
          stage2=[{"name": "heads", "chance": "1/2"}, {"name": "tails", "chance": "1/2"}]),
    scene("table", "States of matter", columns=["State", "Shape", "Particles"], rows=[["Solid", "Fixed", "Close"], ["Liquid", "Flows", "Slide"], ["Gas", "None", "Far apart"]]),
    scene("particles", "Solid, liquid, gas", states=["solid", "liquid", "gas"], notes=["Fixed shape", "Flows", "Spreads out"]),
    scene("pyramid", "Energy pyramid", levels=["Plants", "Herbivores", "Carnivores"], amounts=["100%", "10%", "1%"]),
]


async def test_every_scene_kind_renders_without_falling_back(settings, tmp_path, caplog):
    """Each drawing template must work; a fallback to bullets means a template crashed."""
    from app.generate.models import ScenePlan

    scenes = ALL_KINDS + [scene("compare", "Liquid and gas", left_title="Liquid", left_items=["Flows"], right_title="Gas",
                                right_items=["Spreads out"])]
    scenes = [{**x, "narration": NARRATION + " " + NARRATION} for x in scenes]  # a plan needs at least 260 spoken words
    for n, start in enumerate(range(0, len(scenes), 12)):  # a plan holds at most 14 scenes
        batch = scenes[start:start + 12]
        batch += scenes[:6 - len(batch)] if len(batch) < 6 else []  # a plan needs at least 6 scenes
        plan = ScenePlan.model_validate({"title": "Every scene kind", "scenes": batch})
        result = await render_video(plan, None, tmp_path / str(n), settings, lambda stage: _noop())
        assert result["animation"].stat().st_size > 50_000
    assert "plain bullets" not in caplog.text, caplog.text


async def _noop():
    return None
