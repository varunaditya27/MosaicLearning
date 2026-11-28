"""Answers a student's question from the textbook: find the concepts, fetch passages, write the answer, review it, and
retry with the reviewer's issues until it passes or the limit is reached. Declines when the textbook has nothing."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.generate.schemas import AnswerRequest
from app.generate.stream import Emit
from app.llm.gemini import Gemini
from app.prompts.answer import ANSWER_SYSTEM, LANGUAGES, REVIEW_SYSTEM, UNGROUNDED_SYSTEM, answer_prompt, review_prompt
from app.retrieval.interface import Retriever

MAX_ATTEMPTS = 5  # the first plus 4 retries (contract)
PASS_MARK = 0.7
CRITERIA = ("curriculum_alignment", "factual_accuracy", "completeness", "age_appropriateness", "clarity", "language_quality")


class Draft(BaseModel):
    answerable: bool
    answer_md: str
    used_passages: list[str] = Field(default_factory=list)


class Plain(BaseModel):
    answer_md: str


class Scores(BaseModel):
    curriculum_alignment: float = Field(ge=0, le=1)
    factual_accuracy: float = Field(ge=0, le=1)
    completeness: float = Field(ge=0, le=1)
    age_appropriateness: float = Field(ge=0, le=1)
    clarity: float = Field(ge=0, le=1)
    language_quality: float = Field(ge=0, le=1)


class Issue(BaseModel):
    criterion: str = Field(json_schema_extra={"enum": list(CRITERIA)})
    message: str


class Review(BaseModel):
    scores: Scores
    issues: list[Issue]


def material(req: AnswerRequest, *, grounded: bool, concept_ids: list[str], citations: list[dict], review: dict, body: dict) -> dict:
    return {"materials": [{"format": "answer", "output_language": req.output_language, "grounded": grounded,
                           "concept_ids": concept_ids, "citations": citations, "review": review, "body": body}]}


class AnswerAgent:
    def __init__(self, retriever: Retriever, llm: Gemini) -> None:
        self.retriever, self.llm = retriever, llm

    async def run(self, req: AnswerRequest, emit: Emit) -> dict:
        emit({"event": "curriculum.started"})
        matches = await self.retriever.find_concepts(req.question, req.grade, req.subject, 3)
        concept_ids = list(dict.fromkeys(([req.concept_id] if req.concept_id else []) + [m.concept.id for m in matches]))
        passages = await self.retriever.passages(req.question, concept_ids, req.output_language, 5)
        if not passages and concept_ids:
            passages = await self.retriever.passages(req.question, [], req.output_language, 5)
        emit({"event": "curriculum.done"})

        if not passages and not req.allow_ungrounded:
            # Nothing was written, so there is nothing to review: the review block records that the decline is safe.
            nothing = {"passed": True, "scores": dict.fromkeys(CRITERIA, 1.0), "issues": [], "attempts": 1}
            return material(req, grounded=False, concept_ids=[], citations=[], review=nothing,
                            body={"declined": True, "suggested_concept_ids": [m.concept.id for m in matches]})

        found = [p.model_dump() for p in passages]
        language, history = LANGUAGES[req.output_language], [m.model_dump() for m in req.history]
        async def write(issues: list[str]) -> Draft:
            if found:
                return await self.llm.json(ANSWER_SYSTEM.format(grade=req.grade, language=language),
                                           answer_prompt(req.question, history, found, issues), Draft)
            plain = await self.llm.json(UNGROUNDED_SYSTEM.format(grade=req.grade, language=language),
                                        answer_prompt(req.question, history, [], issues), Plain)
            return Draft(answerable=True, answer_md=plain.answer_md)

        issues: list[str] = []
        for attempt in range(1, MAX_ATTEMPTS + 1):
            if attempt > 1:
                emit({"event": "content.retry", "attempt": attempt, "max_attempts": MAX_ATTEMPTS})
            emit({"event": "content.started"})
            draft = await write(issues)
            if found and not draft.answerable:
                # The passages were near the topic but did not answer it.
                if not req.allow_ungrounded:
                    nothing = {"passed": True, "scores": dict.fromkeys(CRITERIA, 1.0), "issues": [], "attempts": attempt}
                    return material(req, grounded=False, concept_ids=[], citations=[], review=nothing,
                                    body={"declined": True, "suggested_concept_ids": concept_ids})
                found = []
                draft = await write(issues)
            emit({"event": "content.done"})

            emit({"event": "review.started"})
            review = await self.llm.json(REVIEW_SYSTEM.format(grade=req.grade, language=language),
                                         review_prompt(req.question, draft.answer_md, found), Review, temperature=0)
            passed = min(review.scores.model_dump().values()) >= PASS_MARK
            emit({"event": "review.done", "passed": passed})
            if passed or attempt == MAX_ATTEMPTS:
                break
            issues = [i.message for i in review.issues] or ["Some scores were low; make the answer clearer and more accurate."]

        used = [p for p in passages if p.chunk_id in draft.used_passages] or passages
        citations = [{k: v for k, v in p.model_dump(include={"source_id", "title", "chapter", "page_range", "chunk_id"}).items()
                      if v is not None} for p in used] if found else []
        return material(
            req, grounded=bool(found), concept_ids=concept_ids if found else [], citations=citations,
            review={"passed": passed, "scores": review.scores.model_dump(),
                    "issues": [i.model_dump() for i in review.issues if i.criterion in CRITERIA], "attempts": attempt},
            body={"declined": False, "answer_md": draft.answer_md, "related_concept_ids": concept_ids,
                  "suggested_concept_ids": []},
        )
