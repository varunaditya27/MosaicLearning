"""FixtureRetriever: INVENTED example data for one chapter (photosynthesis, Class 7 Science), mirroring
contracts/fixtures/ai. It is not real NCERT content. It lets agents and tests run without Neo4j, ChromaDB or the
embedding model. Do not extend it into a curriculum."""

from __future__ import annotations

import re

from app.retrieval.types import Concept, ConceptMatch, ConceptNotFound, CurriculumContext, Node, Passage, Position

SUBJECT = Node(id="science", name="Science")
CHAPTER = Node(id="nutrition-in-plants", name="Nutrition in Plants")
TOPIC = Node(id="photosynthesis-topic", name="How plants make food")
CONCEPTS = {
    c.id: c for c in [
        Concept(id="ncert-cls7-science-photosynthesis", name="Photosynthesis",
                definition="How green plants make food from light, water and carbon dioxide.", subject="science", grade=7),
        Concept(id="ncert-cls7-science-chlorophyll", name="Chlorophyll",
                definition="The green pigment in leaves that captures light.", subject="science", grade=7),
        Concept(id="ncert-cls7-science-autotrophic-nutrition", name="Autotrophic nutrition",
                definition="Making one's own food, as green plants do.", subject="science", grade=7),
        Concept(id="ncert-cls6-science-parts-of-a-plant", name="Parts of a plant", subject="science", grade=6),
    ]
}
PREREQUISITES = {"ncert-cls7-science-photosynthesis": ["ncert-cls7-science-autotrophic-nutrition"]}
RELATED = {"ncert-cls7-science-photosynthesis": ["ncert-cls7-science-chlorophyll"]}
CROSS = {"ncert-cls7-science-photosynthesis": ["ncert-cls6-science-parts-of-a-plant"]}
PASSAGES = [
    Passage(chunk_id="fixture-chunk-1", source_id="fixture-book-7", title="Example Science Book, Class 7",
            chapter=CHAPTER.name, page_range="1-2", score=0.0, text=(
                "Invented example: green leaves use sunlight, water and carbon dioxide to make food. "
                "The green colour comes from chlorophyll.")),
]


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z]+", text.lower()))


def _overlap(query: str, text: str) -> float:
    q = _words(query)
    return len(q & _words(text)) / len(q) if q else 0.0


class FixtureRetriever:
    async def curriculum_context(self, concept_id: str, grade: int | None = None) -> CurriculumContext:
        if concept_id not in CONCEPTS:
            raise ConceptNotFound(concept_id)
        prereqs = [CONCEPTS[i] for i in PREREQUISITES.get(concept_id, []) if grade is None or CONCEPTS[i].grade <= grade]
        return CurriculumContext(
            concept=CONCEPTS[concept_id], position=Position(subject=SUBJECT, chapter=CHAPTER, topic=TOPIC),
            prerequisites=prereqs, related_concepts=[CONCEPTS[i] for i in RELATED.get(concept_id, [])],
            cross_subject_concepts=[CONCEPTS[i] for i in CROSS.get(concept_id, [])],
        )

    async def find_concepts(self, text: str, grade: int | None, subject: str | None, k: int) -> list[ConceptMatch]:
        matches = [
            ConceptMatch(concept=c, score=s) for c in CONCEPTS.values()
            if (grade is None or c.grade == grade) and (subject is None or c.subject == subject)
            and (s := _overlap(c.name, text)) > 0
        ]
        return sorted(matches, key=lambda m: m.score, reverse=True)[:k]

    async def passages(self, query: str, concept_ids: list[str], language: str, k: int) -> list[Passage]:
        if concept_ids and not set(concept_ids) & set(CONCEPTS):
            return []
        scored = [p.model_copy(update={"score": s}) for p in PASSAGES if (s := _overlap(query, p.text)) >= 0.3]
        return sorted(scored, key=lambda p: p.score, reverse=True)[:k]

    async def subjects(self, grade: int | None) -> list[dict]:
        return [{"id": "science", "name": "Science", "grades": [6, 7]}] if grade in (None, 6, 7) else []

    async def browse(self, subject: str, grade: int) -> dict | None:
        if subject != "science":
            return None
        concepts = [{"id": c.id, "name": c.name} for c in CONCEPTS.values() if c.grade == grade]
        topics = [{"id": TOPIC.id, "name": TOPIC.name, "concepts": concepts}] if concepts else []
        return {"subject": SUBJECT.model_dump(), "chapters": [{"id": CHAPTER.id, "name": CHAPTER.name, "topics": topics}] if topics else []}
