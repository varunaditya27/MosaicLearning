"""The reviewer's scores and the digest of a long transcript."""
from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from app.llm.base import Draft


CRITERIA = ("curriculum_alignment", "factual_accuracy", "completeness", "age_appropriateness", "clarity",
            "language_quality")


class Digest(Draft):
    points: list[str] = Field(description="Short factual statements in the order they were taught")

    @model_validator(mode="after")
    def _check(self) -> "Digest":
        if not 3 <= len(self.points) <= 150 or any(not p.strip() or len(p) > 500 for p in self.points):
            raise ValueError("need 3 to 150 points of 1 to 500 characters each")
        return self


class Scores(Draft):
    curriculum_alignment: float
    factual_accuracy: float
    completeness: float
    age_appropriateness: float
    clarity: float
    language_quality: float


class Issue(Draft):
    criterion: Literal["curriculum_alignment", "factual_accuracy", "completeness", "age_appropriateness",
                       "clarity", "language_quality"]
    message: str


class ReviewDraft(Draft):
    scores: Scores = Field(description="Each score between 0 and 1")
    issues: list[Issue] = Field(description="Concrete problems to fix, empty if none")

    @model_validator(mode="after")
    def _check(self) -> "ReviewDraft":
        if any(not 0 <= v <= 1 for v in self.scores.model_dump().values()):
            raise ValueError("scores must be between 0 and 1")
        return self
