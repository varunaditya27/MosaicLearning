"""The real Retriever: the curriculum graph in Neo4j, the textbook passages and concept vectors in ChromaDB."""

from __future__ import annotations

import asyncio
import logging

from app.retrieval.embedding import CONCEPT_TASK, PASSAGE_TASK, Embedder
from app.retrieval.graph import Graph
from app.retrieval.translate import Translator
from app.retrieval.types import Concept, ConceptMatch, ConceptNotFound, CurriculumContext, Passage, RetrievalError
from app.retrieval.vectors import CONCEPTS, PASSAGES, Vectors, where

log = logging.getLogger(__name__)


class Neo4jChromaRetriever:
    def __init__(self, graph: Graph, vectors: Vectors, embedder: Embedder, translator: Translator, concept_threshold: float,
                 passage_threshold: float) -> None:
        self.graph, self.vectors, self.embedder, self.translator = graph, vectors, embedder, translator
        self.concept_threshold, self.passage_threshold = concept_threshold, passage_threshold

    async def _vector(self, text: str, task: str) -> list[float]:
        """Translate an Indian-language query to English, then embed it. Both are local models on the GPU."""
        english = await asyncio.to_thread(self.translator.to_english, text)
        return await asyncio.to_thread(self.embedder.query, english, task)

    async def _guard(self, work):
        # Rule 5: a store failure is a RetrievalError, never partial data.
        try:
            return await work
        except (ConceptNotFound, RetrievalError):
            raise
        except Exception as exc:
            log.warning("retrieval failed: %s", type(exc).__name__)
            raise RetrievalError(str(exc)) from exc

    # subjects and browse serve /curriculum/* only; agents use the three Retriever methods below.
    async def subjects(self, grade: int | None) -> list[dict]:
        return await self._guard(self.graph.subjects(grade))

    async def browse(self, subject: str, grade: int) -> dict | None:
        return await self._guard(self.graph.browse(subject, grade))

    async def curriculum_context(self, concept_id: str, grade: int | None = None) -> CurriculumContext:
        row = await self._guard(self.graph.context(concept_id, grade))
        if row is None:
            raise ConceptNotFound(concept_id)
        return CurriculumContext.model_validate(row)

    async def find_concepts(self, text: str, grade: int | None, subject: str | None, k: int) -> list[ConceptMatch]:
        async def run() -> list[ConceptMatch]:
            vector = await self._vector(text, CONCEPT_TASK)
            hits = await self.vectors.nearest(CONCEPTS, vector, k, where(grade=grade, subject=subject))
            hits = [h for h in hits if h["score"] >= self.concept_threshold]
            concepts = await self.graph.concepts([h["id"] for h in hits])
            return [ConceptMatch(concept=Concept.model_validate(concepts[h["id"]]), score=min(1.0, h["score"]))
                    for h in hits if h["id"] in concepts]

        return await self._guard(run())

    async def passages(self, query: str, concept_ids: list[str], language: str, k: int) -> list[Passage]:
        # `language` is not needed: the translator reads the language from the script, as find_concepts must.
        async def run() -> list[Passage]:
            chapters = await self.graph.chapters_of(concept_ids) if concept_ids else []
            if concept_ids and not chapters:
                return []
            vector = await self._vector(query, PASSAGE_TASK)
            filters = {"chapter_id": {"$in": chapters}} if chapters else None
            hits = await self.vectors.nearest(PASSAGES, vector, k, filters)
            return [
                Passage(chunk_id=h["id"], source_id=h["metadata"]["source_id"], title=h["metadata"]["title"],
                        chapter=h["metadata"]["chapter"], page_range=h["metadata"]["page_range"], text=h["document"],
                        score=min(1.0, h["score"]))
                for h in hits if h["score"] >= self.passage_threshold
            ]

        return await self._guard(run())
