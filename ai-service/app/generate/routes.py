"""/generate/*. Only `answer` lives here: explanation, notes, quiz, slides and lecture materials are made by the content
engine today (contracts/DECISIONS.md P20, P21)."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.agents.answer_agent import AnswerAgent
from app.errors import ProblemError
from app.generate.schemas import AnswerRequest
from app.generate.stream import ndjson

router = APIRouter(prefix="/generate", tags=["generate"])


@router.post("/answer")
async def generate_answer(body: AnswerRequest, request: Request) -> StreamingResponse:
    state = request.app.state
    if state.llm is None:
        raise ProblemError(503, "upstream_unavailable", "GEMINI_API_KEY is not set.", retryable=False)
    if body.concept_id:
        await state.retriever.curriculum_context(body.concept_id)  # a 404 before the stream starts (contract)
    agent = AnswerAgent(state.retriever, state.llm)
    return StreamingResponse(ndjson(lambda emit: agent.run(body, emit)), media_type="application/x-ndjson")
