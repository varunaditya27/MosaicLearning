"""Schemas the LLM fills in (flat, all fields required) and converters to the contract bodies.

Contract bodies: contracts/schemas/generated-content.json ($defs text_body, quiz_body, slides_body).
"""
from __future__ import annotations

import re
from typing import Literal

from pydantic import Field, model_validator

from app.llm.base import Draft

CRITERIA = ("curriculum_alignment", "factual_accuracy", "completeness", "age_appropriateness", "clarity",
            "language_quality")

# Only these LaTeX commands may appear in an equation. Anything else (\input, \write, \def, ...)
# could read files or run code inside the LaTeX process, so it is rejected before rendering.
LATEX_COMMANDS = {
    "frac", "sqrt", "times", "cdot", "div", "pm", "mp", "pi", "theta", "alpha", "beta", "gamma", "delta",
    "Delta", "lambda", "mu", "sigma", "Sigma", "omega", "Omega", "phi", "rho", "tau", "epsilon", "sum", "int",
    "prod", "infty", "leq", "geq", "neq", "approx", "to", "rightarrow", "leftarrow", "Rightarrow", "mathrm",
    "sin", "cos", "tan", "log", "ln", "exp", "lim", "partial", "left", "right", "ldots", "cdots",
    "propto", "equiv", "vec", "hat", "bar", "overline", "quad", "text", "xrightarrow", "longrightarrow",
    "rightleftharpoons", "uparrow", "downarrow", "mathbf", "le", "ge", "ne", "angle", "circ",
}
_LATEX_CHARS = re.compile(r"^[A-Za-z0-9\s+\-=*/()\[\]{}^_.,:;|<>!'\\%]+$")


def check_latex(src: str) -> str:
    src = src.strip()
    if not src or len(src) > 120:
        raise ValueError("equation must be 1-120 characters")
    if not _LATEX_CHARS.match(src):
        raise ValueError("equation contains characters outside the allowed set")
    for cmd in re.findall(r"\\([A-Za-z]+|.)", src):
        if cmd not in LATEX_COMMANDS and cmd not in {"{", "}", ",", ";", "!", "%", "|", " "}:
            raise ValueError(f"LaTeX command \\{cmd} is not allowed")
    if src.count("{") != src.count("}"):
        raise ValueError("unbalanced braces in equation")
    return src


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


class QuizItem(Draft):
    type: Literal["mcq", "true_false", "short_answer"]
    prompt: str
    options: list[str] = Field(description="2 to 6 choices for mcq, otherwise an empty list")
    answer_index: int = Field(description="Index of the correct option for mcq, otherwise -1")
    answer_bool: bool = Field(description="Correct answer for true_false, otherwise false")
    answer_text: str = Field(description="Model answer for short_answer, otherwise an empty string")
    explanation: str


class QuizDraft(Draft):
    questions: list[QuizItem]

    @model_validator(mode="after")
    def _check(self) -> "QuizDraft":
        if not self.questions:
            raise ValueError("need at least one question")
        for i, q in enumerate(self.questions):
            if not q.prompt.strip() or not q.explanation.strip():
                raise ValueError(f"question {i}: prompt and explanation must not be empty")
            if q.type == "mcq":
                if not 2 <= len(q.options) <= 6 or not 0 <= q.answer_index < len(q.options):
                    raise ValueError(f"question {i}: mcq needs 2-6 options and a valid answer_index")
                if len(set(q.options)) != len(q.options):
                    raise ValueError(f"question {i}: options must be distinct")
            elif q.type == "short_answer" and not q.answer_text.strip():
                raise ValueError(f"question {i}: short_answer needs answer_text")
        return self

    def body(self) -> dict:
        out = []
        for q in self.questions:
            if q.type == "mcq":
                out.append({"type": "mcq", "prompt": q.prompt, "options": q.options,
                            "answer_index": q.answer_index, "explanation": q.explanation})
            elif q.type == "true_false":
                out.append({"type": "true_false", "prompt": q.prompt, "answer": q.answer_bool,
                            "explanation": q.explanation})
            else:
                out.append({"type": "short_answer", "prompt": q.prompt, "answer": q.answer_text,
                            "explanation": q.explanation})
        return {"questions": out}


class Slide(Draft):
    title: str = Field(description="At most 50 characters")
    key_points: list[str] = Field(description="0 to 4 short statements, each at most 90 characters")
    explanation: str = Field(description="The idea in plain words, at most 260 characters, or an empty string")
    example: str = Field(description="A worked example with real numbers or steps, at most 320 characters, or an empty string")
    question: str = Field(description="A check-yourself question, at most 200 characters, or an empty string")
    answer: str = Field(description="The answer to the question, at most 200 characters, or an empty string")


SLIDE_LIMITS = {"title": 50, "explanation": 260, "example": 320, "question": 200, "answer": 200}


class SlidesDraft(Draft):
    """A self-study deck: a student can learn from it without a teacher, and no slide is crowded."""

    deck_title: str = Field(description="At most 70 characters")
    slides: list[Slide] = Field(description="8 to 28 slides, as many as the lecture needs")

    @model_validator(mode="after")
    def _check(self) -> "SlidesDraft":
        if not self.deck_title.strip() or len(self.deck_title) > 70:
            raise ValueError("deck_title must be 1-70 characters")
        if not 8 <= len(self.slides) <= 28:
            raise ValueError("need 8 to 28 slides, as many as the lecture needs")
        for i, s in enumerate(self.slides):
            where = f"slide {i + 1}"
            for field, limit in SLIDE_LIMITS.items():
                if len(getattr(s, field)) > limit:
                    raise ValueError(f"{where}: {field} is over {limit} characters")
            if not s.title.strip():
                raise ValueError(f"{where}: title must not be empty")
            if len(s.key_points) > 4 or any(not p.strip() or len(p) > 90 for p in s.key_points):
                raise ValueError(f"{where}: key points must number at most 4 and be at most 90 characters each")
            if bool(s.question.strip()) != bool(s.answer.strip()):
                raise ValueError(f"{where}: question and answer must both be filled or both empty")
            if not (s.key_points or s.explanation.strip() or s.example.strip() or s.question.strip()):
                raise ValueError(f"{where}: the slide has no content")
        if sum(1 for s in self.slides if s.question.strip()) < 2:
            raise ValueError("at least 2 slides need a check-yourself question")
        from app.render.slides_pdf import split_crowded  # the real layout decides what is too crowded

        self.slides = [Slide(title=s["title"], key_points=s["bullets"], explanation=s["explanation"], example=s["example"],
                             question=s["question"], answer=s["answer"]) for s in split_crowded(self.body()["slides"])]
        return self

    def body(self) -> dict:
        return {"deck_title": self.deck_title,
                "slides": [{"title": s.title, "bullets": s.key_points, "explanation": s.explanation,
                            "example": s.example, "question": s.question, "answer": s.answer}
                           for s in self.slides]}


class Scene(Draft):
    heading: str = Field(description="Scene title, at most 50 characters")
    narration: str = Field(description="What the narrator says, 1 to 3 plain sentences, no markup")
    kind: Literal["bullets", "flow", "equation", "compare"]
    items: list[str] = Field(description="bullets: 2-5 points. flow: 2-5 short step labels. equation: 0-3 "
                                         "caption lines. compare: empty list")
    equation: str = Field(description="LaTeX for kind=equation, otherwise an empty string")
    left_title: str = Field(description="compare only, otherwise an empty string")
    left_items: list[str] = Field(description="compare only, 1-4 points, otherwise an empty list")
    right_title: str = Field(description="compare only, otherwise an empty string")
    right_items: list[str] = Field(description="compare only, 1-4 points, otherwise an empty list")


class ScenePlan(Draft):
    title: str
    scenes: list[Scene] = Field(description="3 to 8 scenes")

    @model_validator(mode="after")
    def _check(self) -> "ScenePlan":
        if not self.title.strip() or not 3 <= len(self.scenes) <= 8:
            raise ValueError("need a title and 3 to 8 scenes")
        for i, s in enumerate(self.scenes):
            where = f"scene {i}"
            if not s.heading.strip() or len(s.heading) > 60:
                raise ValueError(f"{where}: heading must be 1-60 characters")
            if not 20 <= len(s.narration.strip()) <= 600:
                raise ValueError(f"{where}: narration must be 20-600 characters")
            if any(not t.strip() or len(t) > 90 for t in [*s.items, *s.left_items, *s.right_items]):
                raise ValueError(f"{where}: every point must be 1-90 characters")
            if s.kind == "bullets" and not 2 <= len(s.items) <= 5:
                raise ValueError(f"{where}: bullets needs 2-5 items")
            if s.kind == "flow" and not 2 <= len(s.items) <= 5:
                raise ValueError(f"{where}: flow needs 2-5 items")
            if s.kind == "flow" and any(len(t) > 30 for t in s.items):
                raise ValueError(f"{where}: flow step labels must be at most 30 characters")
            if s.kind == "equation":
                if len(s.items) > 3:
                    raise ValueError(f"{where}: equation allows at most 3 caption lines")
                try:
                    check_latex(s.equation)
                except ValueError as exc:
                    raise ValueError(f"{where}: {exc}") from None
            if s.kind == "compare":
                if not (1 <= len(s.left_items) <= 4 and 1 <= len(s.right_items) <= 4):
                    raise ValueError(f"{where}: compare needs 1-4 items on each side")
                if not s.left_title.strip() or not s.right_title.strip():
                    raise ValueError(f"{where}: compare needs both titles")
        return self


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
