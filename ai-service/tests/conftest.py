from __future__ import annotations

import asyncio
import json

import pytest
from fastapi.testclient import TestClient

from app.agents.answer_agent import Draft, Plain, Rewrite
from app.agents.material_agent import QuizDraft, SlidesBody, TextBody
from app.agents.review import Review
from app.config import Settings
from app.main import create_app
from app.retrieval.fixture import FixtureRetriever

GOOD = {k: 0.9 for k in ("curriculum_alignment", "factual_accuracy", "completeness", "age_appropriateness", "clarity", "language_quality")}


class FakeLLM:
    """Stands in for Gemini: answers from the passages it is given and reviews with fixed scores."""

    def __init__(self, scores: dict | None = None, answerable: bool = True) -> None:
        self.scores, self.answerable, self.calls = scores or GOOD, answerable, []
        # What the question is rewritten to when the first search finds nothing; by default something off-topic.
        self.rewrite, self.rewrite_error, self.rewrite_delay = "Something about cricket.", None, 0.0
        self.in_scope, self.used_passages = True, ["fixture-chunk-1"]

    async def json(self, system, prompt, shape, temperature=0.3):
        self.calls.append(shape.__name__)
        if shape is Rewrite:
            if self.rewrite_error:
                raise self.rewrite_error
            await asyncio.sleep(self.rewrite_delay)
            return Rewrite(question=self.rewrite)
        if shape is Draft:
            # `answerable` may be a list: one value per answer written, to script "not answerable, then answerable".
            answerable = self.answerable.pop(0) if isinstance(self.answerable, list) else self.answerable
            return Draft(answerable=answerable, answer_md="Leaves are green because of **chlorophyll**.",
                         used_passages=self.used_passages)
        if shape is Plain:
            return Plain(in_scope=self.in_scope, answer_md="A general answer. This is not from your textbook.")
        if shape is TextBody:
            return TextBody(title="Photosynthesis", sections=[{"heading": "What it is", "body_md": "Plants make **food**."}])
        if shape is QuizDraft:
            return QuizDraft(questions=[
                {"type": "mcq", "prompt": "Which gas?", "options": ["CO2", "O2"], "answer_index": 0, "explanation": "Plants take in CO2."},
                {"type": "mcq", "prompt": "Broken", "options": ["only one"], "answer_index": 3, "explanation": "x"},
                {"type": "true_false", "prompt": "Leaves are green.", "answer_bool": True, "explanation": "Chlorophyll."},
                {"type": "short_answer", "prompt": "Name the pigment.", "answer_text": "Chlorophyll", "explanation": "It is green."}])
        if shape is SlidesBody:
            return SlidesBody(deck_title="Photosynthesis", slides=[{"title": "T" * 80, "bullets": ["a", "b", "c", "d", "e"],
                              "explanation": "e", "example": "x", "question": "Why?", "answer": ""}])
        if shape is Review:
            return Review(scores=self.scores, issues=[])
        raise AssertionError(shape)


@pytest.fixture
def llm() -> FakeLLM:
    return FakeLLM()


@pytest.fixture
def client(llm):
    app = create_app(Settings(retriever="fixture", gemini_api_key=None), retriever=FixtureRetriever(), llm=llm)
    with TestClient(app) as c:
        yield c


def events(response) -> list[dict]:
    return [json.loads(line) for line in response.text.splitlines() if line]
