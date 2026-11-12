"""Explanatory scene types: lists, processes, formulas, comparisons, worked examples and diagrams."""
from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.generate.models.common import Icon, align, check_icons, check_latex, fix_icon, short, trim
from app.generate.models.scenes.base import SceneBase


class Bullets(SceneBase):
    """A recap of 2 to 4 very short points. Use at most twice in a plan, preferably only at the end."""

    kind: Literal["bullets"]
    items: list[str]

    def repair(self) -> None:
        self.items = [trim(t, 60) for t in self.items[:4]]

    def check(self, where: str) -> None:
        if not 2 <= len(self.items) <= 4:
            raise ValueError(f"{where}: bullets needs 2 to 4 items")
        short(self.items, 60, where, "item")


class Flow(SceneBase):
    """A process as 2 to 5 boxes joined by arrows."""

    kind: Literal["flow"]
    steps: list[str] = Field(description="Box labels, at most 25 characters each")
    icons: list[Icon] = Field(description="One icon name per step from the icon list, or none, or an empty list")

    def repair(self) -> None:
        self.steps = [trim(t, 25) for t in self.steps[:5]]
        self.icons = align([fix_icon(i) for i in self.icons], len(self.steps), "none")

    def check(self, where: str) -> None:
        if not 2 <= len(self.steps) <= 5:
            raise ValueError(f"{where}: flow needs 2 to 5 steps")
        short(self.steps, 25, where, "step")
        check_icons(self.icons, len(self.steps), where)


class Equation(SceneBase):
    """One formula, large, with up to 3 short lines saying what each symbol means."""

    kind: Literal["equation"]
    equation: str = Field(description="LaTeX")
    captions: list[str]

    def repair(self) -> None:
        self.captions = [trim(t, 60) for t in self.captions[:3]]

    def check(self, where: str) -> None:
        if len(self.captions) > 3:
            raise ValueError(f"{where}: equation allows at most 3 captions")
        short(self.captions, 60, where, "caption") if self.captions else None
        try:
            check_latex(self.equation)
        except ValueError as exc:
            raise ValueError(f"{where}: {exc}") from None


class Compare(SceneBase):
    """Two columns side by side."""

    kind: Literal["compare"]
    left_title: str
    left_items: list[str]
    right_title: str
    right_items: list[str]

    def repair(self) -> None:
        self.left_title, self.right_title = trim(self.left_title, 30), trim(self.right_title, 30)
        self.left_items = [trim(t, 60) for t in self.left_items[:4]]
        self.right_items = [trim(t, 60) for t in self.right_items[:4]]

    def check(self, where: str) -> None:
        if not (1 <= len(self.left_items) <= 4 and 1 <= len(self.right_items) <= 4):
            raise ValueError(f"{where}: compare needs 1 to 4 items on each side")
        if not self.left_title.strip() or not self.right_title.strip():
            raise ValueError(f"{where}: compare needs both titles")
        short([*self.left_items, *self.right_items], 60, where, "item")


class Steps(SceneBase):
    """A worked example: 2 to 5 lines of LaTeX that appear one after another, each with an optional short note."""

    kind: Literal["steps"]
    lines: list[str] = Field(description="LaTeX, one line of working each")
    notes: list[str] = Field(description="A short note per line (at most 40 characters), or an empty list")

    def repair(self) -> None:
        self.lines = [t.strip() for t in self.lines[:5]]
        self.notes = align([trim(t, 40) for t in self.notes], len(self.lines), "")

    def check(self, where: str) -> None:
        if not 2 <= len(self.lines) <= 5:
            raise ValueError(f"{where}: steps needs 2 to 5 lines")
        for line in self.lines:
            try:
                check_latex(line)
            except ValueError as exc:
                raise ValueError(f"{where}: {exc}") from None
        if self.notes and len(self.notes) != len(self.lines):
            raise ValueError(f"{where}: notes must be an empty list or one per line")
        if any(len(n) > 40 for n in self.notes):
            raise ValueError(f"{where}: every note must be at most 40 characters")


class Cycle(SceneBase):
    """A repeating process: 3 to 6 stages in a circle joined by arrows."""

    kind: Literal["cycle"]
    center: str = Field(description="Name of the cycle, at most 30 characters")
    stages: list[str] = Field(description="At most 26 characters each")
    icons: list[Icon] = Field(description="One icon name per stage from the icon list, or none, or an empty list")

    def repair(self) -> None:
        self.center = trim(self.center, 30)
        self.stages = [trim(t, 26) for t in self.stages[:6]]
        self.icons = align([fix_icon(i) for i in self.icons], len(self.stages), "none")

    def check(self, where: str) -> None:
        if not 3 <= len(self.stages) <= 6:
            raise ValueError(f"{where}: cycle needs 3 to 6 stages")
        short(self.stages, 26, where, "stage")
        check_icons(self.icons, len(self.stages), where)
        if not self.center.strip() or len(self.center) > 30:
            raise ValueError(f"{where}: center must be 1 to 30 characters")


class Diagram(SceneBase):
    """A subject in the middle with 2 to 6 labelled parts around it."""

    kind: Literal["diagram"]
    center: str = Field(description="The subject, at most 30 characters")
    center_icon: Icon = Field(description="An icon name from the icon list, or none")
    parts: list[str] = Field(description="At most 40 characters each")
    icons: list[Icon] = Field(description="One icon name per part from the icon list, or none, or an empty list")

    def repair(self) -> None:
        self.center, self.center_icon = trim(self.center, 30), fix_icon(self.center_icon)
        self.parts = [trim(t, 40) for t in self.parts[:6]]
        self.icons = align([fix_icon(i) for i in self.icons], len(self.parts), "none")

    def check(self, where: str) -> None:
        if not 2 <= len(self.parts) <= 6:
            raise ValueError(f"{where}: diagram needs 2 to 6 parts")
        short(self.parts, 40, where, "part")
        check_icons(self.icons, len(self.parts), where)
        if not self.center.strip() or len(self.center) > 30:
            raise ValueError(f"{where}: center must be 1 to 30 characters")


class Timeline(SceneBase):
    """3 to 6 events in order along a line."""

    kind: Literal["timeline"]
    events: list[str] = Field(description='"when: what" at most 60 characters each')

    def repair(self) -> None:
        self.events = [trim(t, 60) for t in self.events[:6]]

    def check(self, where: str) -> None:
        if not 3 <= len(self.events) <= 6:
            raise ValueError(f"{where}: timeline needs 3 to 6 events")
        short(self.events, 60, where, "event")
