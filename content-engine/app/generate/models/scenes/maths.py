"""Maths scene types: fractions, number lines, charts, shapes, graphs, solids, probability trees and tables."""
from __future__ import annotations

import re
from fractions import Fraction
from typing import Literal

from pydantic import Field

from app.generate.models.common import align, short, trim
from app.generate.models.scenes.base import SceneBase
from app.llm.base import Draft


_FRACTION = re.compile(r"^(\d{1,2})/(\d{1,2})$")


SHAPE_LABELS = {"triangle": 3, "right_triangle": 3, "rectangle": 2, "circle": 1}
GRAPH_DOMAIN = {"line": (-5.0, 5.0), "parabola": (-4.0, 4.0), "sine": (-6.5, 6.5), "exponential": (-3.0, 4.0)}


SOLID_LABELS = {"cube": 1, "cuboid": 3, "cylinder": 2, "cone": 2, "sphere": 1}


class Fractions(SceneBase):
    """Fractions drawn as bars or pies, shaded. Several fractions show equivalence or comparison."""

    kind: Literal["fractions"]
    fractions: list[str] = Field(description='1 to 3 fractions like "3/4", numerator not above the denominator, denominator 2 to 12')
    style: Literal["bar", "pie"]

    def repair(self) -> None:
        self.fractions = [t.strip() for t in self.fractions[:3]]

    def check(self, where: str) -> None:
        if not 1 <= len(self.fractions) <= 3:
            raise ValueError(f"{where}: fractions needs 1 to 3 fractions")
        for f in self.fractions:
            m = _FRACTION.match(f.strip())
            if not m or not 2 <= int(m[2]) <= 12 or int(m[1]) > int(m[2]):
                raise ValueError(f'{where}: "{f}" is not a fraction like 3/4 with a denominator from 2 to 12')


class NumberLine(SceneBase):
    """A number line from start to end with labelled points."""

    kind: Literal["numberline"]
    start: float
    end: float
    points: list[float] = Field(description="1 to 6 values between start and end")
    labels: list[str] = Field(description="A label per point (at most 12 characters), or an empty list")

    def repair(self) -> None:
        self.points = self.points[:6]
        if self.points:  # a point outside the line widens it
            self.start, self.end = min(self.start, *self.points), max(self.end, *self.points)
        self.labels = align([trim(t, 12) for t in self.labels], len(self.points), [f"{p:g}" for p in self.points])

    def check(self, where: str) -> None:
        if not self.start < self.end or self.end - self.start > 10000:
            raise ValueError(f"{where}: numberline needs start below end")
        if not 1 <= len(self.points) <= 6 or any(not self.start <= v <= self.end for v in self.points):
            raise ValueError(f"{where}: numberline needs 1 to 6 points between start and end")
        if self.labels and len(self.labels) != len(self.points):
            raise ValueError(f"{where}: labels must be an empty list or one per point")
        if self.labels:
            short(self.labels, 12, where, "label")


class Chart(SceneBase):
    """A bar chart or line chart of 2 to 6 values."""

    kind: Literal["chart"]
    style: Literal["bar", "line"]
    labels: list[str] = Field(description="At most 14 characters each")
    values: list[float] = Field(description="Not negative, one per label")
    unit: str = Field(description="Unit or axis name, at most 20 characters, or an empty string")

    def repair(self) -> None:
        n = min(len(self.labels), len(self.values), 6)
        self.labels = [trim(t, 14) for t in self.labels[:n]]
        self.values = self.values[:n]
        self.unit = trim(self.unit, 20)

    def check(self, where: str) -> None:
        if not 2 <= len(self.labels) <= 6 or len(self.values) != len(self.labels):
            raise ValueError(f"{where}: chart needs 2 to 6 labels and one value per label")
        if any(v < 0 or v != v or v > 1e9 for v in self.values) or max(self.values) <= 0:
            raise ValueError(f"{where}: chart values must be positive numbers")
        short(self.labels, 14, where, "label")
        if len(self.unit) > 20:
            raise ValueError(f"{where}: unit is over 20 characters")


class Shape(SceneBase):
    """A geometric shape with its measurements written on it."""

    kind: Literal["shape"]
    shape: Literal["triangle", "right_triangle", "rectangle", "circle"]
    labels: list[str] = Field(description="Measurements, at most 16 characters each: triangle and right_triangle "
                                          "bottom, left, right; rectangle width, height; circle radius")
    caption: str = Field(description="A formula or name under the shape, at most 40 characters, or an empty string")

    def repair(self) -> None:
        self.labels = [trim(t, 16) for t in self.labels[: SHAPE_LABELS[self.shape]]]
        self.caption = trim(self.caption, 40)

    def check(self, where: str) -> None:
        if len(self.labels) != SHAPE_LABELS[self.shape]:
            raise ValueError(f"{where}: a {self.shape} needs exactly {SHAPE_LABELS[self.shape]} labels")
        short(self.labels, 16, where, "label")
        if len(self.caption) > 40:
            raise ValueError(f"{where}: caption is over 40 characters")


class Graph(SceneBase):
    """A graph of y = a x + b (line), a x^2 + b (parabola), a sin x + b (sine) or a 2^x + b (exponential)."""

    kind: Literal["graph"]
    graph: Literal["line", "parabola", "sine", "exponential"]
    a: float = Field(description="Steepness, not 0, between -20 and 20")
    b: float = Field(description="Shift up or down, between -20 and 20")
    points: list[float] = Field(description="0 to 3 values of x to mark on the curve. Allowed x: line -5 to 5, "
                                            "parabola -4 to 4, sine -6.5 to 6.5, exponential -3 to 4")

    def repair(self) -> None:
        lo, hi = GRAPH_DOMAIN[self.graph]
        self.points = [x for x in self.points if lo <= x <= hi][:3]

    def check(self, where: str) -> None:
        if abs(self.a) > 20 or abs(self.b) > 20 or self.a == 0:
            raise ValueError(f"{where}: a must not be 0 and a and b must be between -20 and 20")
        lo, hi = GRAPH_DOMAIN[self.graph]
        if len(self.points) > 3 or any(not lo <= x <= hi for x in self.points):
            raise ValueError(f"{where}: mark at most 3 points with x between {lo:g} and {hi:g}")


class Solid(SceneBase):
    """A solid with its measurements. cube: side. cuboid: length, width, height. cylinder, cone: radius, height. sphere: radius."""

    kind: Literal["solid"]
    solid: Literal["cube", "cuboid", "cylinder", "cone", "sphere"]
    labels: list[str] = Field(description="Measurements in the order above, at most 16 characters each, for example 5 cm")
    caption: str = Field(description="The formula, at most 40 characters, for example V = l x w x h, or an empty string")

    def repair(self) -> None:
        self.labels = [trim(t, 16) for t in self.labels[: SOLID_LABELS[self.solid]]]
        self.caption = trim(self.caption, 40)

    def check(self, where: str) -> None:
        if len(self.labels) != SOLID_LABELS[self.solid]:
            raise ValueError(f"{where}: a {self.solid} needs exactly {SOLID_LABELS[self.solid]} labels")
        short(self.labels, 16, where, "label")
        if len(self.caption) > 40:
            raise ValueError(f"{where}: caption is over 40 characters")


class Outcome(Draft):
    name: str = Field(description="At most 14 characters, for example heads")
    chance: str = Field(description="A fraction like 1/2")


class Probability(SceneBase):
    """A tree diagram of one or two stages. Each stage lists its outcomes and their chances, which add up to 1."""

    kind: Literal["probability"]
    stage1: list[Outcome]
    stage2: list[Outcome] = Field(description="The second stage, or an empty list for a one-stage tree")

    def repair(self) -> None:
        self.stage1 = [Outcome(name=trim(o.name, 14), chance=o.chance.strip()) for o in self.stage1[:3]]
        self.stage2 = [Outcome(name=trim(o.name, 14), chance=o.chance.strip()) for o in self.stage2[:3]]

    def check(self, where: str) -> None:
        for name, stage in (("stage1", self.stage1), ("stage2", self.stage2)):
            if not stage and name == "stage2":
                continue
            if not 2 <= len(stage) <= 3 or any(not o.name.strip() or len(o.name) > 14 for o in stage):
                raise ValueError(f"{where}: {name} needs 2 or 3 outcomes with names of at most 14 characters")
            try:
                total = sum(Fraction(o.chance) for o in stage)
            except (ValueError, ZeroDivisionError):
                raise ValueError(f"{where}: every chance in {name} must be a fraction like 1/2") from None
            if total != 1 or any(not 0 < Fraction(o.chance) < 1 for o in stage):
                raise ValueError(f"{where}: the chances in {name} must each be between 0 and 1 and add up to 1")


class Table(SceneBase):
    """A table of 2 to 4 columns and 2 to 5 rows."""

    kind: Literal["table"]
    columns: list[str] = Field(description="At most 16 characters each")
    rows: list[list[str]] = Field(description="Each row has one cell per column, at most 20 characters each")

    def repair(self) -> None:
        self.columns = [trim(t, 16) for t in self.columns[:4]]
        self.rows = [[trim(c, 20) for c in row[: len(self.columns)]] for row in self.rows[:5]]

    def check(self, where: str) -> None:
        if not 2 <= len(self.columns) <= 4 or not 2 <= len(self.rows) <= 5 or any(len(r) != len(self.columns) for r in self.rows):
            raise ValueError(f"{where}: a table needs 2 to 4 columns and 2 to 5 rows with one cell per column")
        short(self.columns, 16, where, "column")
        short([c for r in self.rows for c in r], 20, where, "cell")
