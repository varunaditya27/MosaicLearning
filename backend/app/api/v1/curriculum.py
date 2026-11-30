"""/curriculum/*: passed through to the AI service for any signed-in user. Names are English only."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, Response

from app.clients.ai import AiClient
from app.deps import current_user, get_ai
from app.models import User
from app.schemas.classes import SLUG

router = APIRouter(prefix="/curriculum", tags=["curriculum"], dependencies=[Depends(current_user)])
Grade = Annotated[int, Query(ge=1, le=12)]
Slug = Annotated[str, Query(pattern=SLUG, max_length=120)]


@router.get("/subjects")
def list_subjects(grade: Grade | None = None, ai: AiClient = Depends(get_ai)) -> dict:
    return ai.get("subjects", {"grade": grade})


@router.get("/browse")
def browse(grade: Grade, subject: Slug, ai: AiClient = Depends(get_ai)) -> dict:
    return ai.get("browse", {"grade": grade, "subject": subject})


@router.get("/search")
def search(q: Annotated[str, Query(min_length=1, max_length=500)], grade: Grade | None = None, subject: Slug | None = None,
           limit: Annotated[int, Query(ge=1, le=20)] = 10, ai: AiClient = Depends(get_ai)) -> dict:
    return ai.get("search", {"q": q, "grade": grade, "subject": subject, "limit": limit})


@router.get("/concepts/{concept_id}")
def get_concept(concept_id: Annotated[str, Path(pattern=SLUG, max_length=120)], grade: Grade | None = None,
                ai: AiClient = Depends(get_ai)) -> dict:
    return ai.get(f"context/{concept_id}", {"grade": grade})


SourceId = Annotated[str, Path(pattern=SLUG, max_length=120)]


@router.get("/sources/{source_id}")
def get_source(source_id: SourceId, ai: AiClient = Depends(get_ai)) -> dict:
    return ai.get(f"sources/{source_id}", {})


@router.get("/sources/{source_id}/pdf", response_class=Response)
def get_source_pdf(source_id: SourceId, ai: AiClient = Depends(get_ai)) -> Response:
    # A chapter never changes once ingested, so the browser may keep it for a day.
    return Response(ai.file(f"sources/{source_id}/pdf"), media_type="application/pdf",
                    headers={"Cache-Control": "private, max-age=86400"})
