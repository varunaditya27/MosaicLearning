"""Study material about one concept: explanation, notes, quiz or slides.

The curriculum step reads the concept's place in the graph and its textbook passages; the content step writes the body
in the contract's shape for that format; the review step scores it and sends its issues back, at most 5 generations.
"""

from __future__ import annotations

import json
from typing import Literal

from pydantic import BaseModel

from app.agents.review import MAX_ATTEMPTS, review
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
        feedback = [revision["feedback"]] if revision else []
        task = f"{fmt} about {concept['name']} for grade {grade}"
        for attempt in range(1, MAX_ATTEMPTS + 1):
            if attempt > 1:
                emit({"event": "content.retry", "attempt": attempt, "max_attempts": MAX_ATTEMPTS})
            emit({"event": "content.started"})
            prompt = material_prompt(concept, context.position.model_dump(), prerequisites, passages, previous, feedback)
            body = to_body(fmt, await self.llm.json(system(fmt, grade, language, count), prompt, SHAPES[fmt]))
            emit({"event": "content.done"})
            emit({"event": "review.started"})
            if is_usable(fmt, body):
                checked = await review(self.llm, grade, language, task, json.dumps(body, ensure_ascii=False), passages)
                passed = checked.passed
            else:
                checked, passed = None, False
            emit({"event": "review.done", "passed": passed})
            if passed:
                break
            feedback = ([revision["feedback"]] if revision else []) + (checked.feedback() if checked else ["The draft was empty."])
        if checked is None:
            raise LLMUnavailable("The language model did not write usable material.")

        citations, seen = [], set()
        for p in passages:
            if p["chunk_id"] not in seen:
                seen.add(p["chunk_id"])
                citations.append({k: p[k] for k in ("source_id", "title", "chapter", "page_range", "chunk_id") if p.get(k)})
        return {"materials": [{
            "format": fmt, "output_language": language, "grounded": bool(passages), "concept_ids": [concept_id] if passages else [],
            "citations": citations, "review": checked.block(attempt), "body": body,
        }]}
