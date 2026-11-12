"""Manim scene that draws ONE validated scene spec. Run by `manim render`, never imported by the app.

Input comes from the JSON file named in SCENE_FILE: {"scene": {...}, "hold": seconds, "cues": [seconds, ...]}.
Each draw_<kind> draws what is fixed, then returns its parts in the order of cues.part_labels; each part is revealed
at its cue, which is the moment the narrator says it. The templates live in the scenes package, one module per subject.
The LLM never writes code; it only fills the spec, so layout and timing are fully controlled here.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # manim runs this file as a script, so make the scenes package importable

from scenes.basic import BasicScenes  # noqa: E402
from scenes.biology import BiologyScenes  # noqa: E402
from scenes.chemistry import ChemistryScenes  # noqa: E402
from scenes.engine import EngineScene  # noqa: E402
from scenes.geometry import GeometryScenes  # noqa: E402
from scenes.maths import MathsScenes  # noqa: E402
from scenes.physics import PhysicsScenes  # noqa: E402


class Explainer(BasicScenes, MathsScenes, GeometryScenes, PhysicsScenes, ChemistryScenes, BiologyScenes, EngineScene):
    """Manim only runs classes defined in the file it is given, so the composed scene is declared here."""
