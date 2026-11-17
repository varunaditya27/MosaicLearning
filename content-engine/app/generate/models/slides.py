"""Self-study slide decks: a visual walkthrough plus practice.

The notes say what to remember and the explanation says why and how, so the slides do neither. Each slide shows the structure
of one idea (a flow, a comparison, a formula, a diagram), a worked example with real numbers, or a question to try. Titles are
claims a student could say back, not topic names.

Every stored slide still carries the original text fields (bullets, explanation, example, question, answer), derived from its
layout, so a viewer that knows nothing about layouts shows something sensible. `layout` and `visual` are the additions.
"""
from __future__ import annotations

from typing import Annotated, Literal, Union

from pydantic import Field, model_validator

from app.generate.models.common import ICON_NAMES
from app.llm.base import Draft

LAYOUTS = ("claim", "flow", "compare", "formula", "example", "diagram", "timeline", "table", "terms", "check")
Short = Annotated[str, Field(min_length=1, max_length=44)]


class _Slide(Draft):
    title: str = Field(min_length=1, max_length=50, description="A claim a student could say back, at most 50 characters")


class _Watch(_Slide):
    watch_out: str = Field(max_length=90, description="A common mistake or a limit to remember, or an empty string")


class _Extras(_Watch):
    """What a picture-led slide adds: facts to read at a glance, and one thing to watch out for."""

    facts: list[Annotated[str, Field(min_length=1, max_length=60)]] = Field(
        description="2 to 4 concrete facts, numbers or named things that add information the picture does not show; never repeat the title")


class Claim(_Slide):
    kind: Literal["claim"]
    line: str = Field(min_length=1, max_length=120, description="One supporting sentence")
    icon: str = Field(description="An icon that stands for the idea, or none. One of: " + ", ".join(ICON_NAMES))


class Flow(_Extras):
    kind: Literal["flow"]
    steps: list[Annotated[str, Field(min_length=1, max_length=38)]] = Field(description="2 to 5 short steps in order")
    takeaway: str = Field(min_length=1, max_length=90)


class Compare(_Extras):
    kind: Literal["compare"]
    left_title: str = Field(min_length=1, max_length=24)
    left_items: list[Short] = Field(description="2 to 4 short items")
    right_title: str = Field(min_length=1, max_length=24)
    right_items: list[Short] = Field(description="2 to 4 short items")
    takeaway: str = Field(min_length=1, max_length=90)


class Symbol(Draft):
    symbol: str = Field(min_length=1, max_length=6)
    meaning: str = Field(min_length=1, max_length=40)


class Formula(_Extras):
    kind: Literal["formula"]
    formula: str = Field(min_length=1, max_length=40, description="Plain text, such as F = m x a")
    legend: list[Symbol] = Field(description="2 to 4 symbols and what each means, with units")
    takeaway: str = Field(min_length=1, max_length=90)


class Example(_Watch):
    kind: Literal["example"]
    given: list[Short] = Field(description="1 to 4 facts or numbers the problem starts with")
    steps: list[Annotated[str, Field(min_length=1, max_length=70)]] = Field(description="2 to 4 steps of working")
    result: str = Field(min_length=1, max_length=80, description="The answer with its unit")


class Diagram(_Extras):
    kind: Literal["diagram"]
    center: str = Field(min_length=1, max_length=24, description="The subject in the middle")
    parts: list[Annotated[str, Field(min_length=1, max_length=30)]] = Field(description="3 to 6 labelled parts around it")
    takeaway: str = Field(min_length=1, max_length=90)


class Event(Draft):
    when: str = Field(min_length=1, max_length=14)
    what: str = Field(min_length=1, max_length=44)


class Timeline(_Extras):
    kind: Literal["timeline"]
    events: list[Event] = Field(description="3 to 6 events in order")
    takeaway: str = Field(min_length=1, max_length=90)


class Table(_Watch):
    kind: Literal["table"]
    columns: list[Annotated[str, Field(min_length=1, max_length=18)]] = Field(description="2 to 4 column headings")
    rows: list[list[Annotated[str, Field(min_length=1, max_length=26)]]] = Field(description="2 to 4 rows, each with one cell per column")
    takeaway: str = Field(min_length=1, max_length=90)


class Term(Draft):
    term: str = Field(min_length=1, max_length=24)
    meaning: str = Field(min_length=1, max_length=60)


class Terms(_Slide):
    kind: Literal["terms"]
    terms: list[Term] = Field(description="4 to 6 words the student needs, each with a short meaning")


class Check(_Slide):
    kind: Literal["check"]
    question: str = Field(min_length=1, max_length=160)
    answer: str = Field(min_length=1, max_length=160)


Slide = Annotated[Union[Claim, Flow, Compare, Formula, Example, Diagram, Timeline, Table, Terms, Check], Field(discriminator="kind")]


def _cut(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def _legacy(s) -> dict:
    """The original text fields, derived from a layout, within the contract's limits."""
    bullets, explanation, example, question, answer = [], "", "", "", ""
    if s.kind == "claim":
        explanation = s.line
    elif s.kind == "flow":
        bullets, explanation = s.steps[:4], s.takeaway
    elif s.kind == "compare":
        bullets = [_cut(f"{s.left_title}: {', '.join(s.left_items)}", 90), _cut(f"{s.right_title}: {', '.join(s.right_items)}", 90)]
        explanation = s.takeaway
    elif s.kind == "formula":
        bullets = [s.formula]
        explanation = _cut("; ".join(f"{x.symbol} is {x.meaning}" for x in s.legend), 260)
    elif s.kind == "example":
        bullets = s.given[:4]
        example = _cut(" ".join(f"{i}. {t}" for i, t in enumerate(s.steps, 1)) + f" So {s.result}", 320)
    elif s.kind == "diagram":
        bullets = s.parts[:4]
        explanation = _cut(f"{s.center}: {s.takeaway}", 260)
    elif s.kind == "timeline":
        bullets, explanation = [_cut(f"{e.when}: {e.what}", 90) for e in s.events[:4]], s.takeaway
    elif s.kind == "table":
        bullets, explanation = [_cut(" | ".join(r), 90) for r in s.rows[:4]], _cut(" | ".join(s.columns) + ". " + s.takeaway, 260)
    elif s.kind == "terms":
        bullets = [_cut(f"{t.term}: {t.meaning}", 90) for t in s.terms[:4]]
    else:
        question, answer = s.question, s.answer
    if getattr(s, "facts", None):  # the facts are the most useful short text on a slide, so an old viewer shows them as its bullets
        bullets = s.facts[:4]
    return {"title": s.title, "bullets": bullets, "explanation": explanation, "example": example, "question": question, "answer": answer}


def _visual(s) -> dict:
    """What a layout draws, under the keys the contract names."""
    if s.kind == "claim":
        return {"line": s.line, "icon": s.icon}
    if s.kind == "flow":
        out = {"steps": s.steps, "takeaway": s.takeaway}
    elif s.kind == "compare":
        out = {"left_title": s.left_title, "left_items": s.left_items, "right_title": s.right_title,
               "right_items": s.right_items, "takeaway": s.takeaway}
    elif s.kind == "formula":
        out = {"formula": s.formula, "legend": [x.model_dump() for x in s.legend], "takeaway": s.takeaway}
    elif s.kind == "example":
        out = {"given": s.given, "steps": s.steps, "result": s.result}
    elif s.kind == "diagram":
        out = {"center": s.center, "parts": s.parts, "takeaway": s.takeaway}
    elif s.kind == "timeline":
        out = {"events": [e.model_dump() for e in s.events], "takeaway": s.takeaway}
    elif s.kind == "table":
        out = {"columns": s.columns, "rows": s.rows, "takeaway": s.takeaway}
    elif s.kind == "terms":
        return {"terms": [t.model_dump() for t in s.terms]}
    else:
        return {}
    if getattr(s, "facts", None):
        out["facts"] = s.facts
    if s.watch_out.strip():
        out["watch_out"] = s.watch_out
    return out


_COUNTS = {"flow": ("steps", 2, 5), "compare": ("left_items", 2, 4), "formula": ("legend", 2, 4), "example": ("steps", 2, 4),
           "diagram": ("parts", 3, 6), "timeline": ("events", 3, 6), "table": ("rows", 2, 4), "terms": ("terms", 4, 6)}


class SlidesDraft(Draft):
    """A visual walkthrough: a student can learn the structure of the lesson from it without a teacher."""

    deck_title: str = Field(min_length=1, max_length=70)
    slides: list[Slide] = Field(description="9 to 18 slides, more for a longer lecture")

    @model_validator(mode="after")
    def _check(self) -> "SlidesDraft":
        if not 9 <= len(self.slides) <= 18:
            raise ValueError("need 9 to 18 slides")
        if self.slides[0].kind != "claim" or self.slides[-1].kind != "claim":
            raise ValueError("the first slide must be a claim that poses the question and the last a claim that says what the student can now do")
        if sum(1 for s in self.slides if s.kind == "check") < 2:
            raise ValueError("at least 2 slides must be check slides, each after the ideas it tests")
        if len({s.kind for s in self.slides}) < 4:
            raise ValueError("use at least 4 different layouts so the deck is not one slide repeated")
        for i, (a, b, c) in enumerate(zip(self.slides, self.slides[1:], self.slides[2:]), 1):
            if a.kind == b.kind == c.kind:
                raise ValueError(f"slides {i} to {i + 2} all use the {a.kind} layout; vary them")
        for i, s in enumerate(self.slides, 1):
            if s.kind in _COUNTS:
                field, low, high = _COUNTS[s.kind]
                if not low <= len(getattr(s, field)) <= high:
                    raise ValueError(f"slide {i} ({s.kind}): {field} must have {low} to {high} items")
            if getattr(s, "facts", None) is not None and not 2 <= len(s.facts) <= 4:
                raise ValueError(f"slide {i} ({s.kind}): facts must have 2 to 4 items")
            if s.kind == "table" and (not 2 <= len(s.columns) <= 4 or any(len(r) != len(s.columns) for r in s.rows)):
                raise ValueError(f"slide {i} (table): 2 to 4 columns and every row needs one cell per column")
            if s.kind == "compare" and not 2 <= len(s.right_items) <= 4:
                raise ValueError(f"slide {i} (compare): right_items must have 2 to 4 items")
            if s.kind == "example" and not 1 <= len(s.given) <= 4:
                raise ValueError(f"slide {i} (example): given must have 1 to 4 items")
            if s.kind == "claim" and s.icon != "none" and s.icon not in ICON_NAMES:
                s.icon = "none"  # an unknown icon is dropped, never shown as a wrong picture
        from app.render.slides import crowded_slides  # the real layout decides what is too crowded

        crowded = crowded_slides(self.body()["slides"])
        if crowded:
            raise ValueError(f"slide {crowded[0]} does not fit its page; shorten its text")
        return self

    def body(self) -> dict:
        return {"deck_title": self.deck_title,
                "slides": [{**_legacy(s), "layout": s.kind, "visual": _visual(s)} for s in self.slides]}
