"""Notes and explanation drafts."""
from __future__ import annotations

import re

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


# Notes and explanation share one body shape, so what tells them apart is enforced in the Markdown itself, which holds
# in every language: notes are bullets for recall, an explanation is prose that builds an idea.
_BULLET = re.compile(r"^\s*[-*+]\s+")
_NUMBERED = re.compile(r"^\s*\d+[.)]\s+")
_QUOTE = re.compile(r"^\s*>")
_TERM = re.compile(r"^\s*[-*+]\s+\*\*[^*]+\*\*")


def _lines(markdown: str) -> list[str]:
    return [line for line in markdown.splitlines() if line.strip()]


def _words(line: str) -> int:
    return len(_BULLET.sub("", _NUMBERED.sub("", _QUOTE.sub("", line))).split())


class NotesDraft(TextDraft):
    """A revision sheet: the answer to "what do I need to remember?". Key terms first, terse bullets, a remember list last."""

    sections: list[Section] = Field(description="4 to 7 sections: key terms, 2 to 5 concept sections, remember")

    @model_validator(mode="after")
    def _notes(self) -> "NotesDraft":
        if not 4 <= len(self.sections) <= 7:
            raise ValueError("notes need 4 to 7 sections: Key terms, 2 to 5 concept sections, and Remember")
        terms = [line for line in _lines(self.sections[0].body_md) if _TERM.match(line)]
        if len(terms) < 3:
            raise ValueError("the first section must be the key terms: at least 3 bullets written '- **Term**: short definition'")
        last = [line for line in _lines(self.sections[-1].body_md) if _BULLET.match(line)]
        if not 3 <= len(last) <= 5:
            raise ValueError("the last section must be the facts to remember: 3 to 5 bullets")
        for section in self.sections:
            lines = _lines(section.body_md)
            bullets = [line for line in lines if _BULLET.match(line) or _NUMBERED.match(line)]
            if len(bullets) < 2 or len(bullets) < 0.85 * len(lines):
                raise ValueError(f"section '{section.heading}' must be bullet points for recall, not paragraphs: at least 2 bullets and no prose")
            if any(_words(line) > 28 for line in bullets):
                raise ValueError(f"section '{section.heading}' has a bullet over 28 words: notes are terse, one short line each")
        return self


class ExplanationDraft(TextDraft):
    """An explanation: the answer to "why and how does this work?". Prose that builds up, an everyday comparison, a worked example."""

    sections: list[Section] = Field(description="6 to 8 sections: big idea, 1 to 3 build-up sections, comparison, worked example, common mistakes, one-line summary")

    @model_validator(mode="after")
    def _explanation(self) -> "ExplanationDraft":
        if not 6 <= len(self.sections) <= 8:
            raise ValueError("an explanation needs 6 to 8 sections: big idea, 1 to 3 build-up sections, comparison, worked example, common mistakes, one-line summary")
        bodies = [_lines(s.body_md) for s in self.sections]
        if not any(any(_QUOTE.match(line) for line in lines) for lines in bodies):
            raise ValueError("one section must give an everyday comparison, its first line starting with '> '")
        if not any(sum(1 for line in lines if _NUMBERED.match(line)) >= 3 for lines in bodies):
            raise ValueError("one section must be a worked example as a numbered list of at least 3 steps")
        if not any(2 <= sum(1 for line in lines if _BULLET.match(line)) <= 3 for lines in bodies):
            raise ValueError("one section must list 2 or 3 common mistakes as bullets, each the wrong idea and then the right one")
        prose = [sum(_words(line) for line in lines if not (_BULLET.match(line) or _NUMBERED.match(line) or _QUOTE.match(line))) for lines in bodies]
        if sum(1 for words in prose if words >= 35) < 3:
            raise ValueError("the explanation must teach in flowing paragraphs: at least 3 sections with 35 or more words of prose")
        if len(bodies[-1]) != 1 or _words(bodies[-1][0]) > 45:
            raise ValueError("the last section must be a single sentence of at most 45 words that sums everything up")
        return self
