"""Self-study slide decks."""
from __future__ import annotations

from pydantic import Field, model_validator

from app.llm.base import Draft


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
        from app.render.slides import split_crowded  # the real layout decides what is too crowded

        self.slides = [Slide(title=s["title"], key_points=s["bullets"], explanation=s["explanation"], example=s["example"],
                             question=s["question"], answer=s["answer"]) for s in split_crowded(self.body()["slides"])]
        return self

    def body(self) -> dict:
        return {"deck_title": self.deck_title,
                "slides": [{"title": s.title, "bullets": s.key_points, "explanation": s.explanation,
                            "example": s.example, "question": s.question, "answer": s.answer}
                           for s in self.slides]}
