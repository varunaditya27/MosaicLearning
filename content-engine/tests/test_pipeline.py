from __future__ import annotations

import asyncio
import copy
import json

import pytest

from app.errors import AppError
from app.generate.models import TextDraft
from app.generate.pipeline import generate_all, generate_reviewed
from app.llm.mock import _REPLIES
from tests.conftest import Scripted


def review(score: float, issue: str | None = None) -> str:
    data = copy.deepcopy(_REPLIES["ReviewDraft"])
    data["scores"] = {k: score for k in data["scores"]}
    data["issues"] = [{"criterion": "clarity", "message": issue}] if issue else []
    return json.dumps(data)


TEXT = json.dumps(_REPLIES["TextDraft"])


async def run(llm, settings):
    return await generate_reviewed(llm, settings, fmt="notes", model=TextDraft, transcript="t", grade=6,
                                   subject="science", language="en")


async def test_failed_review_regenerates_with_feedback(settings):
    llm = Scripted([TEXT, review(0.2, "too vague"), TEXT, review(0.9)])
    prompts: list[str] = []
    original = llm._complete

    async def spy(system, prompt, schema, name):
        prompts.append(prompt)
        return await original(system, prompt, schema, name)

    llm._complete = spy
    _, result = await run(llm, settings)
    assert result["passed"] and result["attempts"] == 2
    assert "too vague" in prompts[2]  # the second generation saw the reviewer's issue


async def test_never_passing_returns_best_draft_without_raising(settings):
    llm = Scripted([TEXT, review(0.1), TEXT, review(0.4), TEXT, review(0.3)])
    _, result = await run(llm, settings)
    assert result["passed"] is False and result["attempts"] == settings.max_review_attempts
    assert result["scores"]["clarity"] == 0.4  # the best of the three, not the last


async def test_model_cannot_pass_itself_with_low_scores(settings):
    llm = Scripted([TEXT, review(0.5)] * 3)
    _, result = await run(llm, settings)
    assert result["passed"] is False  # pass/fail comes from our threshold on the scores


async def test_failure_in_one_format_cancels_the_others(settings):
    started = asyncio.Event()

    class Slow(Scripted):
        async def _complete(self, system, prompt, schema, name):
            if name == "QuizDraft":
                raise AppError(503, "upstream_unavailable", "down")
            started.set()
            await asyncio.sleep(30)
            return TEXT

    llm = Slow()
    async def stage(_): pass
    with pytest.raises(AppError):
        await asyncio.wait_for(generate_all(
            llm, settings, transcript="t", grade=6, subject="science", language="en",
            text_formats=["explanation", "quiz"], want_plan=False, on_stage=stage), 5)
    await asyncio.sleep(0.05)
    assert [t for t in asyncio.all_tasks() if t is not asyncio.current_task()] == []  # nothing left running
