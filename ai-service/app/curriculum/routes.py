"""/curriculum/*: reads of the curriculum graph for the Backend (contracts/openapi/ai-service.yaml)."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Request
from fastapi.responses import FileResponse

from app.curriculum.schemas import BrowseOut, ContextOut, SearchOut, SourceOut, SubjectsOut
from app.curriculum.sources import chapter_pdf, describe
from app.errors import ProblemError

router = APIRouter(prefix="/curriculum", tags=["curriculum"])
SLUG = r"^[a-z0-9]+(-[a-z0-9]+)*$"
Grade = Annotated[int, Query(ge=1, le=12)]
Slug = Annotated[str, Query(pattern=SLUG, max_length=120)]
NO_NONE = {"response_model_exclude_none": True}


def retriever(request: Request):
    return request.app.state.retriever


@router.get("/subjects", response_model=SubjectsOut)
async def list_subjects(grade: Grade | None = None, r=Depends(retriever)) -> dict:
    return {"items": await r.subjects(grade)}


@router.get("/browse", response_model=BrowseOut)
async def browse(grade: Grade, subject: Slug, r=Depends(retriever)) -> dict:
    found = await r.browse(subject, grade)
    if found is None:
        raise ProblemError(404, "not_found", "No such subject.")
    return found


@router.get("/search", response_model=SearchOut, **NO_NONE)
async def search(q: Annotated[str, Query(min_length=1, max_length=500)], grade: Grade | None = None,
                 subject: Slug | None = None, limit: Annotated[int, Query(ge=1, le=20)] = 10, r=Depends(retriever)) -> dict:
    return {"items": await r.find_concepts(q, grade, subject, limit)}


@router.get("/context/{concept_id}", response_model=ContextOut, **NO_NONE)
async def context(concept_id: Annotated[str, Path(pattern=SLUG, max_length=120)], grade: Grade | None = None,
                  r=Depends(retriever)):
    return await r.curriculum_context(concept_id, grade)


def _pdf(request: Request, source_id: str):
    path = chapter_pdf(request.app.state.settings.raw_dir, source_id)
    if path is None:
        raise ProblemError(404, "not_found", "No textbook file for that source.")
    return path


@router.get("/sources/{source_id}", response_model=SourceOut)
async def get_source(request: Request, source_id: Annotated[str, Path(pattern=SLUG, max_length=120)]) -> dict:
    return {"source_id": source_id, **describe(_pdf(request, source_id))}


@router.get("/sources/{source_id}/pdf", response_class=FileResponse)
async def get_source_pdf(request: Request, source_id: Annotated[str, Path(pattern=SLUG, max_length=120)]) -> FileResponse:
    return FileResponse(_pdf(request, source_id), media_type="application/pdf")
