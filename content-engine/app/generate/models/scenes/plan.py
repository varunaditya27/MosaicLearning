"""The scene union and the video plan."""
from __future__ import annotations

from typing import Annotated, Union

from pydantic import Field, model_validator

from app.generate.models.scenes.base import check_scene, coerce_scene
from app.generate.models.scenes.biology import Cell, Punnett, Pyramid
from app.generate.models.scenes.chemistry import Atom, Molecule, Reaction
from app.generate.models.scenes.general import Bullets, Compare, Cycle, Diagram, Equation, Flow, Steps, Timeline
from app.generate.models.scenes.maths import Chart, Fractions, Graph, NumberLine, Probability, Shape, Solid, Table
from app.generate.models.scenes.physics import Circuit, Forces, Particles, Rays, Wave
from app.llm.base import Draft


Scene = Annotated[
    Union[Bullets, Flow, Equation, Compare, Steps, Fractions, NumberLine, Chart, Cycle, Diagram, Forces, Shape, Timeline,
          Reaction, Atom, Molecule, Cell, Punnett, Circuit, Wave, Graph, Rays, Solid, Probability, Table, Particles, Pyramid],
    Field(discriminator="kind"),
]


class ScenePlan(Draft):
    title: str
    scenes: list[Scene] = Field(description="6 to 14 scenes, 2 to 4 minutes of narration in all")

    @model_validator(mode="after")
    def _check(self) -> "ScenePlan":
        if not self.title.strip() or len(self.title) > 70:
            raise ValueError("title must be 1 to 70 characters")
        if not 6 <= len(self.scenes) <= 14:
            raise ValueError("need 6 to 14 scenes")
        for i, s in enumerate(self.scenes):
            if s.kind == "steps" and len(s.lines) == 1:  # one line of working is a formula, not steps
                s = self.scenes[i] = Equation(kind="equation", heading=s.heading, narration=s.narration,
                                              equation=s.lines[0], captions=[n for n in s.notes if n][:1])
            check_scene(coerce_scene(s), f"scene {i + 1}")
        if sum(1 for s in self.scenes if s.kind == "bullets") > 2:
            raise ValueError("use at most 2 bullets scenes; draw the other ideas with a diagram, chart, steps or another visual")
        words = sum(len(s.narration.split()) for s in self.scenes)
        if not 260 <= words <= 700:
            raise ValueError(f"the narration has {words} words; it should be between 260 and 700 (2 to 4 minutes)")
        return self
