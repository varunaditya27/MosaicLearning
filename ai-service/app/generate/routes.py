"""/generate/*: answers to students, study material about one concept, and study material from a lecture."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from app.agents.answer_agent import AnswerAgent
from app.agents.lecture_agent import LectureAgent
from app.agents.material_agent import MaterialAgent
from app.errors import ProblemError
from app.generate.schemas import AnswerRequest, ConceptGenerateRequest, LectureMaterialsRequest, QuizGenerateRequest
from app.generate.stream import ndjson

router = APIRouter(prefix="/generate", tags=["generate"])


def _llm(request: Request):
    if request.app.state.llm is None:
        raise ProblemError(503, "upstream_unavailable", "GEMINI_API_KEY is not set.", retryable=False)
    return request.app.state.llm


def _stream(work) -> StreamingResponse:
    return StreamingResponse(ndjson(work), media_type="application/x-ndjson")


@router.post("/answer")
async def generate_answer(body: AnswerRequest, request: Request) -> StreamingResponse:
    state = request.app.state
    _llm(request)
    if body.concept_id:
        await state.retriever.curriculum_context(body.concept_id)  # a 404 before the stream starts (contract)
    agent = AnswerAgent(state.retriever, state.llm)
    return _stream(lambda emit: agent.run(body, emit))


async def _material(fmt: str, body: ConceptGenerateRequest, request: Request, count: int = 5) -> StreamingResponse:
    llm = _llm(request)
    await request.app.state.retriever.curriculum_context(body.concept_id)  # a 404 before the stream starts (contract)
    agent = MaterialAgent(request.app.state.retriever, llm)
    revision = body.revision.model_dump() if body.revision else None
    return _stream(lambda emit: agent.run(fmt, body.concept_id, body.grade, body.output_language, emit, count=count, revision=revision))


@router.post("/explanation")
async def generate_explanation(body: ConceptGenerateRequest, request: Request) -> StreamingResponse:
    return await _material("explanation", body, request)


@router.post("/notes")
async def generate_notes(body: ConceptGenerateRequest, request: Request) -> StreamingResponse:
    return await _material("notes", body, request)


@router.post("/slides")
async def generate_slides(body: ConceptGenerateRequest, request: Request) -> StreamingResponse:
    return await _material("slides", body, request)


@router.post("/quiz")
async def generate_quiz(body: QuizGenerateRequest, request: Request) -> StreamingResponse:
    return await _material("quiz", body, request, body.question_count)


@router.post("/lecture-materials")
async def generate_lecture_materials(body: LectureMaterialsRequest, request: Request) -> StreamingResponse:
    agent = LectureAgent(request.app.state.retriever, _llm(request))
    return _stream(lambda emit: agent.run(body.model_dump(), emit))
