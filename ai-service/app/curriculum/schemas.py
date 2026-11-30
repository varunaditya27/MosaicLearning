"""Response shapes of /curriculum/* (contracts/openapi/ai-service.yaml)."""

from __future__ import annotations

from pydantic import BaseModel

from app.retrieval.types import ConceptMatch, CurriculumContext, Node


class Subject(BaseModel):
    id: str
    name: str
    grades: list[int]


class SubjectsOut(BaseModel):
    items: list[Subject]


class BrowseConcept(BaseModel):
    id: str
    name: str


class BrowseTopic(BaseModel):
    id: str
    name: str
    concepts: list[BrowseConcept]


class BrowseChapter(BaseModel):
    id: str
    name: str
    topics: list[BrowseTopic]


class BrowseOut(BaseModel):
    subject: Node
    chapters: list[BrowseChapter]


class SearchOut(BaseModel):
    items: list[ConceptMatch]


ContextOut = CurriculumContext


class SourceOut(BaseModel):
    source_id: str
    page_count: int
    first_page: int  # the page number printed on the PDF's first page; citations use printed numbers
