"""The shapes in contracts/retrieval-interface.md, field for field."""

from __future__ import annotations

from pydantic import BaseModel


class Concept(BaseModel):
    id: str
    name: str
    definition: str | None = None
    subject: str
    grade: int


class Node(BaseModel):
    id: str
    name: str


class Position(BaseModel):
    subject: Node
    chapter: Node
    topic: Node


class CurriculumContext(BaseModel):
    concept: Concept
    position: Position
    prerequisites: list[Concept]
    related_concepts: list[Concept]
    cross_subject_concepts: list[Concept]


class ConceptMatch(BaseModel):
    concept: Concept
    score: float


class Passage(BaseModel):
    chunk_id: str
    source_id: str
    title: str
    chapter: str | None = None
    page_range: str | None = None
    text: str  # internal only: feeds prompts, never an API response
    score: float


class RetrievalError(Exception):
    """Neo4j or ChromaDB is unreachable or failed. The caller maps it to `upstream_unavailable`."""


class ConceptNotFound(Exception):
    """`concept_id` does not exist. The caller maps it to `not_found`."""
