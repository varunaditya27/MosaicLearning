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
                 passage_threshold: float, passage_floor: float, concept_confirms: float) -> None:
        self.graph, self.vectors, self.embedder, self.translator = graph, vectors, embedder, translator
        self.concept_threshold, self.passage_threshold = concept_threshold, passage_threshold
        self.passage_floor, self.concept_confirms = passage_floor, concept_confirms

    async def _english(self, text: str) -> str:
        """Translate an Indian-language query to English. A local model on the GPU."""
        return await asyncio.to_thread(self.translator.to_english, text)

    async def _embed(self, english: str, task: str) -> list[float]:
        return await asyncio.to_thread(self.embedder.query, english, task)

    async def _vector(self, text: str, task: str) -> list[float]:
        return await self._embed(await self._english(text), task)

    async def _relevant(self, hits: list[dict], english: str, topic_known: bool) -> list[dict]:
        """A passage scoring `passage_threshold` or more is relevant on its own. One between `passage_floor` and that is
        relevant when the topic is confirmed: the caller already knows it (it passed concept_ids), or the best matching
        concept scores `concept_confirms` or more. Short plain questions ("What are proteins?") score just under the
        strong line; on data/eval the two-part rule keeps 99% of them where a single line kept 92%."""
        above = [h for h in hits if h["score"] >= self.passage_floor]
        strong = [h for h in above if h["score"] >= self.passage_threshold]
        if topic_known or len(strong) == len(above):
            return above if topic_known else strong
        nearest = await self.vectors.nearest(CONCEPTS, await self._embed(english, CONCEPT_TASK), 1, None)
        return above if nearest and nearest[0]["score"] >= self.concept_confirms else strong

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
    async def ready(self) -> dict[str, bool]:
        """Whether each outside store answers now, for the health check."""
        async def answers(check) -> bool:
            try:
                await asyncio.wait_for(check, 3)
                return True
            except Exception:
                return False

        return {"neo4j": await answers(self.graph.driver.verify_connectivity()), "chroma": await answers(self.vectors.heartbeat())}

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
            english = await self._english(query)
            filters = {"chapter_id": {"$in": chapters}} if chapters else None
            hits = await self.vectors.nearest(PASSAGES, await self._embed(english, PASSAGE_TASK), k, filters)
            return [
                Passage(chunk_id=h["id"], source_id=h["metadata"]["source_id"], title=h["metadata"]["title"],
                        chapter=h["metadata"]["chapter"], page_range=h["metadata"]["page_range"], text=h["document"],
                        score=min(1.0, h["score"]))
                for h in await self._relevant(hits, english, bool(concept_ids))
            ]

        return await self._guard(run())
