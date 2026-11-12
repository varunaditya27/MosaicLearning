"""Quiz drafts."""
from __future__ import annotations

from typing import Literal

from pydantic import Field, model_validator

from app.llm.base import Draft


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
