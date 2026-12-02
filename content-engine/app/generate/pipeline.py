from __future__ import annotations

import asyncio
import json
from collections.abc import Awaitable, Callable
from typing import TypeVar

from app.config import Settings
from app.generate.models import (CRITERIA, Digest, ExplanationDraft, NotesDraft, QuizDraft, ReviewDraft, ScenePlan, SlidesDraft)
from app.generate.prompts import REVIEW_SYSTEM, SYSTEM, build_prompt, digest_prompt, review_prompt, words_for
from app.llm.base import Draft, LLMClient

D = TypeVar("D", bound=Draft)

TEXT_FORMATS: dict[str, type[Draft]] = {
    "explanation": ExplanationDraft, "notes": NotesDraft, "quiz": QuizDraft, "slides": SlidesDraft,
}


# A picture of these kinds only makes sense when the lecture is about it. Anything else is the model filling space.
_MATHS_ONLY = {"graph": ("graph",), "fractions": ("fraction",), "numberline": ("number line",),
               "probability": ("probab", "chance"), "solid": ("cube", "cuboid", "cylinder", "cone", "sphere")}


def plan_problems(plan: ScenePlan, subject: str, transcript: str, language: str) -> list[str]:
    """Faults in a video plan that no schema can see: a length outside 2 to 4 minutes, pictures unrelated to the lecture and the same picture twice in a row."""
    maths, lecture, problems = subject.strip().lower() in {"maths", "math", "mathematics"}, transcript.lower(), []
    for i, scene in enumerate(plan.scenes, 1):
        words = _MATHS_ONLY.get(scene.kind)
        if words and not maths and not any(w in lecture for w in words):
            problems.append(f"scene {i} is a {scene.kind} picture but the lecture never mentions it; choose the picture its narration needs")
    for i, (a, b) in enumerate(zip(plan.scenes, plan.scenes[1:]), 1):
        if a.kind == b.kind:
            problems.append(f"scenes {i} and {i + 1} both use a {a.kind} picture; vary the pictures")
    words, low, high = sum(len(s.narration.split()) for s in plan.scenes), words_for(language, 260), words_for(language, 700)
    if not low <= words <= high:
        problems.append(f"the narration has {words} words; it should be between {low} and {high} (2 to 4 minutes)")
    return problems


async def generate_reviewed(llm: LLMClient, settings: Settings, *, fmt: str, model: type[D], transcript: str,
                            grade: int, subject: str, language: str, revision=None) -> tuple[D, dict]:
    """Generate, have a second LLM call score it, and retry with the reviewer's issues as feedback.

    `passed` is computed here from the scores, never taken from the model. After the last attempt the
    best-scoring draft is returned with passed=false instead of raising (the human decides).
    """
    feedback = ""
    best: tuple[float, D, dict] | None = None
    for attempt in range(1, settings.max_review_attempts + 1):
        draft = await llm.generate_json(
            SYSTEM, build_prompt(fmt, transcript, grade, subject, language, feedback, revision=revision), model)
        problems = plan_problems(draft, subject, transcript, language) if fmt == "plan" else []
        if problems:  # no need to pay for a review: the faults are already known
            feedback = "\n".join(f"- {p}" for p in problems)
            if best is None:
                best = (-1.0, draft, {"passed": False, "scores": {c: 0.0 for c in CRITERIA}, "attempts": attempt,
                                      "issues": [{"criterion": "clarity", "message": p} for p in problems]})
            continue
        body = draft.body() if hasattr(draft, "body") else draft.model_dump()
        review = await llm.generate_json(
            REVIEW_SYSTEM, review_prompt(fmt, transcript, grade, subject, language, json.dumps(body)),
            ReviewDraft)
        scores = review.scores.model_dump()
        passed = all(scores[c] >= settings.review_pass_score for c in CRITERIA)
        result = {"passed": passed, "scores": scores, "attempts": attempt,
                  "issues": [i.model_dump() for i in review.issues]}
        mean = sum(scores.values()) / len(scores)
        if best is None or mean > best[0]:
            best = (mean, draft, result)
        if passed:
            break
        feedback = "\n".join(f"- {i.criterion}: {i.message}" for i in review.issues) or "- raise overall quality"
    assert best is not None
    _, draft, result = best
    result["attempts"] = attempt  # generations actually used, even when the best draft was an earlier one
    return draft, result


def material(fmt: str, language: str, body: dict, review: dict) -> dict:
    """One item of GenerationResult.materials. No curriculum retrieval here, so never grounded."""
    return {"format": fmt, "output_language": language, "grounded": False, "concept_ids": [],
            "citations": [], "review": review, "body": body}


async def generate_all(llm: LLMClient, settings: Settings, *, transcript: str, grade: int, subject: str,
                       language: str, text_formats: list[str], want_plan: bool,
                       on_stage: Callable[[str], Awaitable[None]], revision=None) -> tuple[dict[str, dict], tuple[ScenePlan, dict] | None]:
    gate = asyncio.Semaphore(settings.llm_concurrency)  # stay gentle with free-tier rate limits

    async def run(fmt: str, model: type[Draft]):
        async with gate:
            return await generate_reviewed(llm, settings, fmt=fmt, model=model, transcript=transcript,
                                           grade=grade, subject=subject, language=language, revision=revision)

    if len(transcript) > settings.digest_above_chars:
        await on_stage("condensing")
        digest = await llm.generate_json(SYSTEM, digest_prompt(transcript), Digest)
        transcript = "\n".join(f"- {p}" for p in digest.points)
    await on_stage("writing")
    jobs = {f: run(f, TEXT_FORMATS[f]) for f in text_formats}
    if want_plan:
        jobs["plan"] = run("plan", ScenePlan)
    tasks = {k: asyncio.create_task(c) for k, c in jobs.items()}
    try:
        await asyncio.gather(*tasks.values())
    except BaseException:
        for t in tasks.values():  # a failure or cancel must not leave sibling LLM calls running
            t.cancel()
        await asyncio.gather(*tasks.values(), return_exceptions=True)
        raise
    done = {k: t.result() for k, t in tasks.items()}
    texts = {f: material(f, language, done[f][0].body(), done[f][1]) for f in text_formats}
    plan = done.get("plan")
    return texts, plan
