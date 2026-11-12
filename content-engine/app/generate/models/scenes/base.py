"""The base of every scene type, and the rules every scene must meet."""
from __future__ import annotations

from pydantic import Field

from app.generate.models.common import trim, trim_narration
from app.llm.base import Draft


class SceneBase(Draft):
    heading: str = Field(description="Scene title, at most 50 characters")
    narration: str = Field(description="What the narrator says, 1 to 4 plain sentences, 60 to 450 characters. It "
                                       "explains what the picture shows and must not repeat the words on screen")

    def repair(self) -> None:
        """Fix what is safe to fix (too long, too many, misaligned) so a plan is not rejected over trimmable details."""

    def check(self, where: str) -> None:
        """Raise ValueError for what cannot be fixed without changing its meaning."""


def coerce_scene(s: SceneBase) -> SceneBase:
    s.heading = trim(s.heading, 50)
    s.narration = trim_narration(s.narration)
    s.repair()
    return s


def check_scene(s: SceneBase, where: str) -> None:
    if not s.heading.strip() or len(s.heading) > 50:
        raise ValueError(f"{where}: heading must be 1 to 50 characters")
    if not 60 <= len(s.narration.strip()) <= 450:
        raise ValueError(f"{where}: narration must be 60 to 450 characters")
    s.check(where)
