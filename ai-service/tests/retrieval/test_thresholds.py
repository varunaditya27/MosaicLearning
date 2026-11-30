"""Which passages count as relevant. A passage scoring 0.60 or more always counts. One scoring 0.50 to 0.60 counts only when
the best matching concept also scores 0.52 or more, or when the caller already knows the topic (it passes concept_ids).
The numbers come from data/eval: measured on 930 plain on-topic and 56 off-topic questions, this keeps 99% of the
first kind and lets 1 of 56 of the second through (docs/AI-SERVICE.md)."""

import pytest

from app.retrieval.neo4j_chroma import Neo4jChromaRetriever

STRONG, FLOOR, CONFIRMS = 0.60, 0.50, 0.52


def hit(i: int, score: float) -> dict:
    return {"id": f"c{i}", "document": f"text {i}", "score": score,
            "metadata": {"source_id": "s", "title": "t", "chapter": "1. Chapter", "page_range": "1"}}


class Vectors:
    def __init__(self, passages: list[float], concept: float | None = None):
        self.passages = [hit(i, s) for i, s in enumerate(passages)]
        self.concepts = [] if concept is None else [{"id": "k", "score": concept}]
        self.asked: list[str] = []

    async def nearest(self, collection, vector, k, where):
        self.asked.append(collection)
        return (self.passages if collection == "passages" else self.concepts)[:k]


class Graph:
    async def chapters_of(self, ids):
        return ["ch1"] if ids else []


class Embedder:
    def query(self, text, task):
        return [0.0]


class Translator:
    def to_english(self, text):
        return text


def retriever(vectors: Vectors) -> Neo4jChromaRetriever:
    return Neo4jChromaRetriever(Graph(), vectors, Embedder(), Translator(), 0.55, STRONG, FLOOR, CONFIRMS)


async def scores(vectors: Vectors, concept_ids: list[str] | None = None) -> list[float]:
    return [p.score for p in await retriever(vectors).passages("q", concept_ids or [], "en", 5)]


async def test_a_strong_match_counts_without_asking_the_concept_index():
    v = Vectors([0.65, 0.61])
    assert await scores(v) == [0.65, 0.61]
    assert v.asked == ["passages"]


async def test_a_borderline_passage_counts_when_a_concept_agrees():
    v = Vectors([0.57, 0.51], concept=0.53)
    assert await scores(v) == [0.57, 0.51]


async def test_a_borderline_passage_does_not_count_when_no_concept_agrees():
    assert await scores(Vectors([0.57, 0.51], concept=0.45)) == []
    assert await scores(Vectors([0.57, 0.51], concept=None)) == []


async def test_strong_ones_survive_when_the_borderline_ones_are_not_confirmed():
    assert await scores(Vectors([0.70, 0.57, 0.51], concept=0.45)) == [0.70]


async def test_below_the_floor_never_counts():
    assert await scores(Vectors([0.49], concept=0.95)) == []


async def test_a_known_topic_needs_only_the_floor():
    v = Vectors([0.52, 0.48])
    assert await scores(v, ["ncert-cls6-science-universe"]) == [0.52]
    assert v.asked == ["passages"]


async def test_k_still_bounds_the_result():
    v = Vectors([0.9, 0.8, 0.7, 0.65])
    assert len(await retriever(v).passages("q", [], "en", 2)) == 2
