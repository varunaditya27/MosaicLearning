"""Physics scene types: forces, circuits, waves, light rays and moving particles."""
from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.generate.models.common import align, short, trim
from app.generate.models.scenes.base import SceneBase
from app.llm.base import Draft


CIRCUIT_PARTS = {"simple": 2, "series": 3, "parallel": 3}
WAVE_MARKS = {"transverse": ("wavelength", "amplitude", "crest", "trough"), "longitudinal": ("wavelength", "compression", "rarefaction")}


RAY_MARKS = {
    "reflection": ("incident ray", "reflected ray", "normal", "angle of incidence", "angle of reflection"),
    "refraction": ("incident ray", "refracted ray", "normal", "angle of incidence", "angle of refraction"),
    "convex_lens": ("principal axis", "focus", "parallel rays", "refracted rays"),
    "concave_lens": ("principal axis", "focus", "parallel rays", "diverging rays"),
}


class Force(Draft):
    label: str = Field(description="At most 24 characters, for example Push 20 N")
    direction: Literal["left", "right", "up", "down"]
    size: int = Field(description="1 small, 2 medium, 3 large")


class Forces(SceneBase):
    """An object with 1 to 4 force arrows, each in a different direction."""

    kind: Literal["forces"]
    object: str = Field(description="At most 20 characters")
    forces: list[Force]

    def repair(self) -> None:
        self.object = trim(self.object, 20)
        seen, forces = set(), []
        for f in self.forces:
            if f.direction not in seen and len(forces) < 4:
                seen.add(f.direction)
                forces.append(Force(label=trim(f.label, 24), direction=f.direction, size=min(3, max(1, f.size))))
        self.forces = forces

    def check(self, where: str) -> None:
        if not 1 <= len(self.forces) <= 4 or len({f.direction for f in self.forces}) != len(self.forces):
            raise ValueError(f"{where}: forces needs 1 to 4 forces, each in a different direction")
        if any(not 1 <= f.size <= 3 or not f.label.strip() or len(f.label) > 24 for f in self.forces):
            raise ValueError(f"{where}: each force needs a label of at most 24 characters and a size from 1 to 3")
        if not self.object.strip() or len(self.object) > 20:
            raise ValueError(f"{where}: object must be 1 to 20 characters")


class Circuit(SceneBase):
    """A circuit with moving current. simple: battery, bulb. series and parallel: battery, bulb, bulb."""

    kind: Literal["circuit"]
    circuit: Literal["simple", "series", "parallel"]
    labels: list[str] = Field(description="Battery first, then the bulbs; at most 16 characters each, for example Battery 6 V")

    def repair(self) -> None:
        self.labels = [trim(t, 16) for t in self.labels[: CIRCUIT_PARTS[self.circuit]]]

    def check(self, where: str) -> None:
        if len(self.labels) != CIRCUIT_PARTS[self.circuit]:
            raise ValueError(f"{where}: a {self.circuit} circuit needs exactly {CIRCUIT_PARTS[self.circuit]} labels")
        short(self.labels, 16, where, "label")


class Wave(SceneBase):
    """A moving wave with 1 to 4 of its features marked, in the order they are spoken."""

    kind: Literal["wave"]
    wave: Literal["transverse", "longitudinal"]
    marks: list[Literal["wavelength", "amplitude", "crest", "trough", "compression", "rarefaction"]] = Field(
        description="transverse: wavelength, amplitude, crest, trough. longitudinal: wavelength, compression, rarefaction")

    def repair(self) -> None:
        self.marks = list(dict.fromkeys(x for x in self.marks if x in WAVE_MARKS[self.wave]))[:4]

    def check(self, where: str) -> None:
        if not 1 <= len(self.marks) <= 4 or any(x not in WAVE_MARKS[self.wave] for x in self.marks):
            raise ValueError(f"{where}: a {self.wave} wave can mark only {', '.join(WAVE_MARKS[self.wave])}")


class Rays(SceneBase):
    """A light-ray diagram with 1 to 5 features marked, in the order they are spoken."""

    kind: Literal["rays"]
    rays: Literal["reflection", "refraction", "convex_lens", "concave_lens"]
    angle: int = Field(description="Angle of the incident ray to the normal, 20 to 70 (mirror and glass only)")
    marks: list[Literal["incident ray", "reflected ray", "refracted ray", "normal", "angle of incidence", "angle of reflection",
                        "angle of refraction", "principal axis", "focus", "parallel rays", "refracted rays", "diverging rays"]] = Field(
        description="reflection: incident ray, reflected ray, normal, angle of incidence, angle of reflection. refraction: "
                    "incident ray, refracted ray, normal, angle of incidence, angle of refraction. lenses: principal axis, "
                    "focus, parallel rays, refracted rays (convex) or diverging rays (concave)")

    def repair(self) -> None:
        self.angle = min(70, max(20, self.angle))
        self.marks = list(dict.fromkeys(x for x in self.marks if x in RAY_MARKS[self.rays]))[:5]

    def check(self, where: str) -> None:
        if not 1 <= len(self.marks) <= 5 or any(x not in RAY_MARKS[self.rays] for x in self.marks):
            raise ValueError(f"{where}: a {self.rays} diagram can mark only {', '.join(RAY_MARKS[self.rays])}")


class Particles(SceneBase):
    """Particles of 1 to 3 states of matter, moving."""

    kind: Literal["particles"]
    states: list[Literal["solid", "liquid", "gas"]] = Field(description="1 to 3 different states")
    notes: list[str] = Field(description="A short note per state (at most 24 characters), or an empty list")

    def repair(self) -> None:
        self.states = list(dict.fromkeys(self.states))[:3]
        self.notes = align([trim(t, 24) for t in self.notes], len(self.states), "")

    def check(self, where: str) -> None:
        if not 1 <= len(self.states) <= 3 or len(set(self.states)) != len(self.states):
            raise ValueError(f"{where}: particles needs 1 to 3 different states")
        if self.notes and len(self.notes) != len(self.states):
            raise ValueError(f"{where}: notes must be an empty list or one per state")
        if any(len(n) > 24 for n in self.notes):
            raise ValueError(f"{where}: every note must be at most 24 characters")
