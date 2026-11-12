"""Notes and explanation drafts."""
from __future__ import annotations

from pydantic import Field, model_validator

from app.llm.base import Draft


class Section(Draft):
    heading: str = Field(description="Short section heading")
    body_md: str = Field(description="Section text in Markdown")


class TextDraft(Draft):
    title: str
    sections: list[Section] = Field(description="3 to 8 sections")

    @model_validator(mode="after")
    def _check(self) -> "TextDraft":
        if not self.title.strip() or not 1 <= len(self.sections) <= 10:
            raise ValueError("need a title and between 1 and 10 sections")
        if any(not s.heading.strip() or not s.body_md.strip() for s in self.sections):
            raise ValueError("every section needs a heading and body_md")
        return self

    def body(self) -> dict:
        return self.model_dump()
