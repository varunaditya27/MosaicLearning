"""Answers a student's question from the textbook: find the concepts, fetch passages, write the answer, review it, and
retry with the reviewer's issues until it passes or the limit is reached. Declines when the textbook has nothing."""

from __future__ import annotations

import asyncio

from pydantic import BaseModel, Field

from app.agents.review import MAX_ATTEMPTS, NOTHING_TO_REVIEW, review
from app.generate.schemas import AnswerRequest
from app.generate.stream import Emit
from app.llm.gemini import Gemini, LLMUnavailable
from app.prompts.answer import ANSWER_SYSTEM, LANGUAGES, REWRITE_SYSTEM, UNGROUNDED_SYSTEM, answer_prompt, rewrite_prompt
from app.retrieval.interface import Retriever

# The rewrite is an extra try before declining. A slow or failing model must not hold up the decline for long.
REWRITE_SECONDS = 10.0
REWRITE_CHARS = 500


class Draft(BaseModel):
    answerable: bool
    answer_md: str
    used_passages: list[str] = Field(default_factory=list)


class Plain(BaseModel):
    in_scope: bool
    answer_md: str


class Rewrite(BaseModel):
    question: str


def material(req: AnswerRequest, *, grounded: bool, concept_ids: list[str], citations: list[dict], review: dict, body: dict) -> dict:
    return {"materials": [{"format": "answer", "output_language": req.output_language, "grounded": grounded,
                           "concept_ids": concept_ids, "citations": citations, "review": review, "body": body}]}


class AnswerAgent:
    def __init__(self, retriever: Retriever, llm: Gemini) -> None:
        self.retriever, self.llm = retriever, llm

    async def _search(self, req: AnswerRequest, text: str):
        matches = await self.retriever.find_concepts(text, req.grade, req.subject, 3)
        concept_ids = list(dict.fromkeys(([req.concept_id] if req.concept_id else []) + [m.concept.id for m in matches]))
        passages = await self.retriever.passages(text, concept_ids, req.output_language, 5)
        if not passages and concept_ids:
            passages = await self.retriever.passages(text, [], req.output_language, 5)
        return matches, concept_ids, passages

    async def _standalone(self, req: AnswerRequest) -> str | None:
        """The question as a standalone English one, for a follow-up ("why does that happen?"), a spelling slip or an
        Indian language typed in English letters, none of which the textbook search can match. None when the model
        cannot be reached in time or has nothing to change."""
        history = [m.model_dump() for m in req.history]
        try:
            reply = await asyncio.wait_for(
                self.llm.json(REWRITE_SYSTEM, rewrite_prompt(req.question, history), Rewrite, temperature=0.0), REWRITE_SECONDS)
        except (LLMUnavailable, TimeoutError):
            return None
        text = reply.question.strip()[:REWRITE_CHARS]
        return text if text and text != req.question.strip() else None

    async def run(self, req: AnswerRequest, emit: Emit) -> dict:
        emit({"event": "curriculum.started"})
        matches, concept_ids, passages = await self._search(req, req.question)
        rewritten = False

        async def search_again() -> bool:
            """The one try at a rewrite for this question, whether the first search found nothing or found passages that
            turn out not to answer it (a vague follow-up can still pull in one weak passage). True if it found passages."""
            nonlocal matches, concept_ids, passages, rewritten
            rewritten = True
            standalone = await self._standalone(req)
            again = await self._search(req, standalone) if standalone else None
            if again and again[2]:
                matches, concept_ids, passages = again
            return bool(again and again[2])

        if not passages:
            await search_again()
        emit({"event": "curriculum.done"})

        if not passages and not req.allow_ungrounded:
            # Nothing was written, so there is nothing to review: the review block records that the decline is safe.
            return material(req, grounded=False, concept_ids=[], citations=[], review=NOTHING_TO_REVIEW,
                            body={"declined": True, "suggested_concept_ids": [m.concept.id for m in matches]})

        found = [p.model_dump() for p in passages]
        language, history = LANGUAGES[req.output_language], [m.model_dump() for m in req.history]
        async def write(issues: list[str]) -> Draft:
            if found:
                return await self.llm.json(ANSWER_SYSTEM.format(grade=req.grade, language=language),
                                           answer_prompt(req.question, history, found, issues), Draft)
            plain = await self.llm.json(UNGROUNDED_SYSTEM.format(grade=req.grade, language=language),
                                        answer_prompt(req.question, history, [], issues), Plain)
            return Draft(answerable=plain.in_scope, answer_md=plain.answer_md)

        issues: list[str] = []
        for attempt in range(1, MAX_ATTEMPTS + 1):
            if attempt > 1:
                emit({"event": "content.retry", "attempt": attempt, "max_attempts": MAX_ATTEMPTS})
            emit({"event": "content.started"})
            draft = await write(issues)
            if found and not draft.answerable and not rewritten and await search_again():
                found = [p.model_dump() for p in passages]
                draft = await write(issues)
            if found and not draft.answerable:
                # The passages were near the topic but did not answer it.
                if not req.allow_ungrounded:
                    return material(req, grounded=False, concept_ids=[], citations=[], review=NOTHING_TO_REVIEW | {"attempts": attempt},
                                    body={"declined": True, "suggested_concept_ids": concept_ids})
                found = []
                draft = await write(issues)
            emit({"event": "content.done"})
            if not found and not draft.answerable:
                # Not school science, or not for a child: the same decline as when the textbook has nothing.
                return material(req, grounded=False, concept_ids=[], citations=[], review=NOTHING_TO_REVIEW | {"attempts": attempt},
                                body={"declined": True, "suggested_concept_ids": [m.concept.id for m in matches]})

            emit({"event": "review.started"})
            checked = await review(self.llm, req.grade, req.output_language, f"Answer this question: {req.question}", draft.answer_md, found)
            emit({"event": "review.done", "passed": checked.passed})
            if checked.passed or attempt == MAX_ATTEMPTS:
                break
            issues = checked.feedback()

        # Only passages the model named count. When it names none we can find, the answer carries no citation and is not
        # called grounded, rather than being credited to every passage that was retrieved.
        used = [p for p in passages if p.chunk_id in draft.used_passages] if found else []
        grounded = bool(found and used)
        citations = [{k: v for k, v in p.model_dump(include={"source_id", "title", "chapter", "page_range", "chunk_id"}).items()
                      if v is not None} for p in used] if grounded else []
        return material(
            req, grounded=grounded, concept_ids=concept_ids if grounded else [], citations=citations,
            review=checked.block(attempt),
            body={"declined": False, "answer_md": draft.answer_md, "related_concept_ids": concept_ids,
                  "suggested_concept_ids": []},
        )
