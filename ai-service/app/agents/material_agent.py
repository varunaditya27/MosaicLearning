"""Study material about one concept: explanation, notes, quiz or slides.

The curriculum step reads the concept's place in the graph and its textbook passages; the content step writes the body
in the contract's shape for that format; the review step scores it and sends its issues back, at most 5 generations.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Literal

from pydantic import BaseModel

from app.agents.review import MAX_ATTEMPTS, Review, review
from app.generate.stream import Emit
from app.llm.gemini import Gemini, LLMUnavailable
from app.prompts.material import material_prompt, system
from app.retrieval.interface import Retriever

Format = Literal["explanation", "notes", "quiz", "slides"]


class Section(BaseModel):
    heading: str
    body_md: str


class TextBody(BaseModel):
    title: str
    sections: list[Section]


class Question(BaseModel):
    type: Literal["mcq", "true_false", "short_answer"]
    prompt: str
    options: list[str] = []
    answer_index: int = 0
    answer_bool: bool = False
    answer_text: str = ""
    explanation: str


class QuizDraft(BaseModel):
    questions: list[Question]


class Slide(BaseModel):
    title: str
    bullets: list[str]
    explanation: str
    example: str
    question: str
    answer: str


class SlidesBody(BaseModel):
    deck_title: str
    slides: list[Slide]


SHAPES = {"explanation": TextBody, "notes": TextBody, "quiz": QuizDraft, "slides": SlidesBody}


def clip(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def to_body(fmt: str, draft: BaseModel) -> dict:
    """The draft in generated-content.json's shape. The model fills one flat question shape; here it becomes the
    contract's three question types, and slide text is held to the contract's lengths."""
    if fmt == "quiz":
        questions = []
        for q in draft.questions:
            if q.type == "mcq" and 2 <= len(q.options) <= 6 and 0 <= q.answer_index < len(q.options):
                questions.append({"type": "mcq", "prompt": q.prompt, "options": q.options, "answer_index": q.answer_index,
                                  "explanation": q.explanation})
            elif q.type == "true_false":
                questions.append({"type": "true_false", "prompt": q.prompt, "answer": q.answer_bool, "explanation": q.explanation})
            elif q.type == "short_answer" and q.answer_text:
                questions.append({"type": "short_answer", "prompt": q.prompt, "answer": q.answer_text, "explanation": q.explanation})
        return {"questions": questions}
    if fmt == "slides":
        slides = []
        for s in draft.slides:
            question, answer = clip(s.question, 200), clip(s.answer, 200)
            if not (question and answer):
                question = answer = ""
            slides.append({"title": clip(s.title, 50) or "Slide", "bullets": [clip(b, 90) for b in s.bullets[:4]],
                           "explanation": clip(s.explanation, 260), "example": clip(s.example, 320),
                           "question": question, "answer": answer})
        return {"deck_title": clip(draft.deck_title, 70) or "Slides", "slides": slides}
    return draft.model_dump()


def is_usable(fmt: str, body: dict) -> bool:
    key = {"quiz": "questions", "slides": "slides"}.get(fmt, "sections")
    return len(body[key]) > 0


async def write_reviewed(llm: Gemini, fmt: str, grade: int, language: str, count: int, emit: Emit, task: str,
                         prompt: Callable[[list[str]], str], sources: list[dict], first_feedback: list[str],
                         index: int | None = None, system_prompt: str | None = None) -> tuple[dict, Review, int]:
    """Write one material and review it, sending the review's issues back into the next draft, at most MAX_ATTEMPTS
    times. `prompt(feedback)` builds the content prompt; `sources` are what the reviewer checks the facts against.
    Stage events carry `material_index` when `index` is given."""
    tag = {} if index is None else {"material_index": index}
    feedback, checked, body = list(first_feedback), None, {}
    for attempt in range(1, MAX_ATTEMPTS + 1):
        if attempt > 1:
            emit({"event": "content.retry", "attempt": attempt, "max_attempts": MAX_ATTEMPTS} | tag)
        emit({"event": "content.started"} | tag)
        body = to_body(fmt, await llm.json(system_prompt or system(fmt, grade, language, count), prompt(feedback), SHAPES[fmt]))
        emit({"event": "content.done"} | tag)
        emit({"event": "review.started"} | tag)
        if is_usable(fmt, body):
            checked = await review(llm, grade, language, task, json.dumps(body, ensure_ascii=False), sources)
            passed = checked.passed
        else:
            passed = False
        emit({"event": "review.done", "passed": passed} | tag)
        if passed:
            return body, checked, attempt
        feedback = list(first_feedback) + (checked.feedback() if is_usable(fmt, body) else ["The draft was empty."])
    if checked is None:
        raise LLMUnavailable("The language model did not write usable material.")
    return body, checked, MAX_ATTEMPTS


def citations_of(passages: list[dict]) -> list[dict]:
    citations, seen = [], set()
    for p in passages:
        if p["chunk_id"] not in seen:
            seen.add(p["chunk_id"])
            citations.append({k: p[k] for k in ("source_id", "title", "chapter", "page_range", "chunk_id") if p.get(k)})
    return citations


class MaterialAgent:
    def __init__(self, retriever: Retriever, llm: Gemini) -> None:
        self.retriever, self.llm = retriever, llm

    async def run(self, fmt: Format, concept_id: str, grade: int, language: str, emit: Emit, *, count: int = 5,
                  revision: dict | None = None) -> dict:
        emit({"event": "curriculum.started"})
        context = await self.retriever.curriculum_context(concept_id, grade)
        concept = context.concept.model_dump()
        query = f"{concept['name']}: {concept.get('definition') or ''}"
        passages = [p.model_dump() for p in await self.retriever.passages(query, [concept_id], language, 6)]
        emit({"event": "curriculum.done"})

        prerequisites = [p.name for p in context.prerequisites]
        previous = json.dumps(revision["previous_body"], ensure_ascii=False) if revision else None
        body, checked, attempt = await write_reviewed(
            self.llm, fmt, grade, language, count, emit, f"{fmt} about {concept['name']} for grade {grade}",
            lambda feedback: material_prompt(concept, context.position.model_dump(), prerequisites, passages, previous, feedback),
            passages, [revision["feedback"]] if revision else [])
        return {"materials": [{
            "format": fmt, "output_language": language, "grounded": bool(passages), "concept_ids": [concept_id] if passages else [],
            "citations": citations_of(passages), "review": checked.block(attempt), "body": body,
        }]}
