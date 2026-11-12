"""Chemistry scene types: reactions, atoms and molecules."""
from __future__ import annotations

import re
from typing import Literal

from pydantic import Field

from app.generate.models.common import trim
from app.generate.models.scenes.base import SceneBase
from app.llm.base import Draft


MOLECULES = ("water", "carbon_dioxide", "methane", "ammonia", "oxygen", "hydrogen", "nitrogen")


_FORMULA = re.compile(r"^[0-9]{0,2}[A-Z][A-Za-z0-9_{}()^+\-]{0,18}$")


class Species(Draft):
    formula: str = Field(description="With its coefficient, for example 2H_2 or CO_2")
    name: str = Field(description="Plain name, at most 20 characters, for example hydrogen")


class Reaction(SceneBase):
    """A chemical equation: 1 to 3 reactants, an arrow, 1 to 3 products."""

    kind: Literal["reaction"]
    reactants: list[Species]
    products: list[Species]
    condition: str = Field(description="Written over the arrow, at most 20 characters, for example heat, or an empty string")

    def repair(self) -> None:
        self.reactants = [Species(formula=x.formula.strip(), name=trim(x.name, 20)) for x in self.reactants[:3]]
        self.products = [Species(formula=x.formula.strip(), name=trim(x.name, 20)) for x in self.products[:3]]
        self.condition = trim(self.condition, 20)

    def check(self, where: str) -> None:
        if not (1 <= len(self.reactants) <= 3 and 1 <= len(self.products) <= 3):
            raise ValueError(f"{where}: a reaction needs 1 to 3 reactants and 1 to 3 products")
        for x in (*self.reactants, *self.products):
            if not _FORMULA.match(x.formula) or not x.name.strip() or len(x.name) > 20:
                raise ValueError(f"{where}: \"{x.formula}\" must be a formula like 2H_2 or CO_2 with a name of at most 20 characters")
        if len(self.condition) > 20:
            raise ValueError(f"{where}: condition is over 20 characters")


class Atom(SceneBase):
    """An atom of one of the first 20 elements: nucleus and electron shells."""

    kind: Literal["atom"]
    name: str = Field(description="Element name, at most 20 characters")
    symbol: str = Field(description="One or two letters")
    protons: int = Field(description="1 to 20")
    neutrons: int = Field(description="0 to 40")

    def repair(self) -> None:
        self.name, self.symbol = trim(self.name, 20), self.symbol.strip()[:2]

    def check(self, where: str) -> None:
        if not 1 <= self.protons <= 20 or not 0 <= self.neutrons <= 40:
            raise ValueError(f"{where}: an atom needs 1 to 20 protons and 0 to 40 neutrons")
        if not self.name.strip() or not 1 <= len(self.symbol) <= 2 or not self.symbol.isalpha():
            raise ValueError(f"{where}: an atom needs a name and a symbol of one or two letters")


class Molecule(SceneBase):
    """A ball-and-stick model of a molecule."""

    kind: Literal["molecule"]
    molecule: Literal["water", "carbon_dioxide", "methane", "ammonia", "oxygen", "hydrogen", "nitrogen"]
