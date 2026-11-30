from __future__ import annotations

from typing import Protocol

from app.retrieval.types import ConceptMatch, CurriculumContext, Passage


class Retriever(Protocol):
    async def curriculum_context(self, concept_id: str, grade: int | None = None) -> CurriculumContext:
        """Raises ConceptNotFound. When `grade` is given, prerequisites above it are omitted."""

    async def find_concepts(self, text: str, grade: int | None, subject: str | None, k: int) -> list[ConceptMatch]:
        """Concepts that match free text, best first, at most `k` (1..20)."""

    async def passages(self, query: str, concept_ids: list[str], language: str, k: int) -> list[Passage]:
        """Source passages supporting `query`, best first, at most `k` (1..10), restricted to `concept_ids` when non-empty."""
