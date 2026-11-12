"""Biology scene types: cells, gene crosses and energy pyramids."""
from __future__ import annotations

from typing import Literal

from pydantic import Field

from app.generate.models.common import align, short, trim
from app.generate.models.scenes.base import SceneBase


ORGANELLES = ("cell_membrane", "cell_wall", "cytoplasm", "nucleus", "mitochondria", "chloroplast", "vacuole")


PLANT_ONLY = {"cell_wall", "chloroplast"}


def _genotype(text: str) -> str:
    """Two letters of one gene, the capital first: tT becomes Tt."""
    text = text.strip()
    return "".join(sorted(text, key=lambda c: (c.islower(), c))) if len(text) == 2 and text.isalpha() else text


class Cell(SceneBase):
    """A plant or animal cell with 2 to 6 of its parts labelled, in the order they are spoken."""

    kind: Literal["cell"]
    cell: Literal["animal", "plant"]
    labels: list[Literal["cell_membrane", "cell_wall", "cytoplasm", "nucleus", "mitochondria", "chloroplast", "vacuole"]]

    def repair(self) -> None:
        self.labels = list(dict.fromkeys(x for x in self.labels if self.cell == "plant" or x not in PLANT_ONLY))[:6]

    def check(self, where: str) -> None:
        if not 2 <= len(self.labels) <= 6 or any(x in PLANT_ONLY and self.cell == "animal" for x in self.labels):
            raise ValueError(f"{where}: a cell needs 2 to 6 distinct parts it really has (an animal cell has no cell wall or chloroplast)")


class Punnett(SceneBase):
    """A Punnett square for a cross of two parents with one gene each."""

    kind: Literal["punnett"]
    parent1: str = Field(description="Two letters, for example Tt")
    parent2: str = Field(description="Two letters of the same gene, for example Tt")
    caption: str = Field(description="The result in words, at most 40 characters, for example 3 tall : 1 short")

    def repair(self) -> None:
        self.parent1, self.parent2 = (_genotype(g) for g in (self.parent1, self.parent2))
        self.caption = trim(self.caption, 40)

    def check(self, where: str) -> None:
        for g in (self.parent1, self.parent2):
            if len(g) != 2 or not g.isalpha():
                raise ValueError(f"{where}: each parent is two letters, like Tt")
        if self.parent1.lower()[0] != self.parent2.lower()[0] or self.parent1.lower()[0] != self.parent1.lower()[1] or self.parent2.lower()[0] != self.parent2.lower()[1]:
            raise ValueError(f"{where}: both parents must carry the same gene, like Tt and Tt")
        if len(self.caption) > 40:
            raise ValueError(f"{where}: caption is over 40 characters")


class Pyramid(SceneBase):
    """Layers of a pyramid such as an energy pyramid, bottom layer first."""

    kind: Literal["pyramid"]
    levels: list[str] = Field(description="2 to 5 layers, bottom first, at most 22 characters each")
    amounts: list[str] = Field(description="An amount per layer (at most 8 characters, for example 10%), or an empty list")

    def repair(self) -> None:
        self.levels = [trim(t, 22) for t in self.levels[:5]]
        self.amounts = align([trim(t, 8) for t in self.amounts], len(self.levels), "")

    def check(self, where: str) -> None:
        if not 2 <= len(self.levels) <= 5:
            raise ValueError(f"{where}: a pyramid needs 2 to 5 levels")
        short(self.levels, 22, where, "level")
        if self.amounts and len(self.amounts) != len(self.levels):
            raise ValueError(f"{where}: amounts must be an empty list or one per level")
