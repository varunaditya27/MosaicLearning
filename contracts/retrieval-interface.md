<div align="center">

# Retrieval interface

The only seam between the agents (Member B) and the data layer (Member C), inside the AI service.

</div>

The only seam between the agents (Member B) and the data layer (Member C), both inside the AI
service. Agents never touch Neo4j or ChromaDB. Member C is the only code that does.

Frozen with the other contracts at the end of Phase 0. Python 3.11+, `async def` throughout.

```python
from typing import Protocol
from pydantic import BaseModel


class Concept(BaseModel):              # same fields as schemas/curriculum-context.json#/$defs/concept
    id: str                            # slug, e.g. "ncert-cls7-science-photosynthesis"
    name: str
    definition: str | None = None
    subject: str                       # slug
    grade: int                         # 1-12


class Node(BaseModel):
    id: str
    name: str


class Position(BaseModel):
    subject: Node
    chapter: Node
    topic: Node


class CurriculumContext(BaseModel):    # same shape as schemas/curriculum-context.json
    concept: Concept
    position: Position
    prerequisites: list[Concept]
    related_concepts: list[Concept]
    cross_subject_concepts: list[Concept]


class ConceptMatch(BaseModel):
    concept: Concept
    score: float                       # 0..1, higher is better


class Passage(BaseModel):
    chunk_id: str
    source_id: str
    title: str
    chapter: str | None = None
    page_range: str | None = None      # e.g. "112-114"
    text: str                          # INTERNAL ONLY, see rules
    score: float                       # 0..1, higher is better


class RetrievalError(Exception):
    """Neo4j or ChromaDB is unreachable or failed. The caller maps it to `upstream_unavailable`."""


class ConceptNotFound(Exception):
    """`concept_id` does not exist. The caller maps it to `not_found`."""


class Retriever(Protocol):
    async def curriculum_context(self, concept_id: str, grade: int | None = None) -> CurriculumContext:
        """Raises ConceptNotFound. When `grade` is given, prerequisites above it are omitted."""

    async def find_concepts(
        self, text: str, grade: int | None, subject: str | None, k: int
    ) -> list[ConceptMatch]:
        """Concepts that match free text, best first, at most `k` (1..20).
        `text` may be in any supported language and may be long (a lecture transcript chunk)."""

    async def passages(
        self, query: str, concept_ids: list[str], language: str, k: int
    ) -> list[Passage]:
        """Source passages supporting `query`, best first, at most `k` (1..10), restricted to
        `concept_ids` when the list is non-empty. `language` is the language of `query`."""
```

## Rules

1. Empty means no match. Both `find_concepts` and `passages` return `[]` when nothing is
   relevant. The retriever applies its own relevance threshold, so anything it returns counts as
   relevant. Agents decide `grounded: false`, `declined: true` and the transcript-only fallback from
   an empty result, never from a score they interpret themselves.
2. Order and bounds. Results are sorted by `score` descending and never exceed `k`.
3. Passage text never leaves the AI service. `Passage.text` feeds prompts only. Only citation
   references (`source_id`, `title`, `chapter`, `page_range`, `chunk_id`) appear in API responses.
4. Multilingual input. Queries arrive in `en`, `hi`, `kn`, `te` or `ta`. Source text is mostly
   English. Member C chooses the multilingual embedding model in Phase 1.
5. Errors. Raise `ConceptNotFound` or `RetrievalError`. Never return partial data on failure.
6. No side effects. The interface is read-only. Ingestion is a separate offline job owned by C.
7. Stable ids. Concept ids are slugs that survive re-ingestion of the graph.

## Implementations

| Class | Owner | Phase | Notes |
|-------|-------|-------|-------|
| `FixtureRetriever` | C | early Phase 1 | Hand-written data for one chapter (photosynthesis, Class 7 Science). Lets B build and test every agent. No Neo4j or ChromaDB needed |
| `Neo4jChromaRetriever` | C | Phase 2 | The real implementation, behind the same interface. B changes nothing |

Agents receive a `Retriever` by constructor injection (`CurriculumAgent(retriever)`), so swapping
the implementation is a one-line change at app start-up.
