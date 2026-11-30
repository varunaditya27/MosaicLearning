"""Offline: rebuild Neo4j and ChromaDB from the seed graph and the textbook PDFs. Safe to run again; it replaces what
was there, and concept ids come from the seed, so they never change.

The running service keeps answering while this runs, and a failure leaves the old data in place: the new ChromaDB
collections are built under temporary names, the graph is replaced in one transaction, and only then are the
collections swapped in.

    docker compose run --rm ai-service python /data/ingestion/load.py
"""

from __future__ import annotations

import json
from pathlib import Path

import chromadb
import numpy as np
from neo4j import GraphDatabase

from app.config import get_settings
from app.retrieval.embedding import Embedder
from app.retrieval.vectors import CONCEPTS, PASSAGES
from chunks import chunk
from pdf_text import read_pages

DATA = Path(__file__).resolve().parents[1]
SEED = DATA / "graph" / "seeds" / "ncert-science.json"
SCHEMA = DATA / "graph" / "schema" / "constraints.cypher"
RELATED_MIN = 0.75  # cosine similarity between two concept descriptions above which they are linked as related
RELATED_MAX = 3


def load_graph(tx, seed: dict, related: list[tuple[str, str]]) -> None:
    """Replace the graph. Run inside one write transaction, so readers see the old graph until the new one is complete."""
    tx.run("MATCH (n) WHERE n:Subject OR n:Chapter OR n:Topic OR n:Concept DETACH DELETE n")
    subject = seed["subject"]
    tx.run("CREATE (:Subject {id: $id, name: $name})", subject)
    for ch in seed["chapters"]:
        tx.run(
            """MATCH (s:Subject {id: $subject})
               CREATE (s)-[:HAS_CHAPTER]->(ch:Chapter {id: $id, name: $name, grade: $grade, number: $number})
               WITH ch UNWIND range(0, size($topics) - 1) AS i
               WITH ch, i, $topics[i] AS t
               CREATE (ch)-[:HAS_TOPIC]->(topic:Topic {id: t.id, name: t.name, order: i})
               WITH topic, t UNWIND range(0, size(t.concepts) - 1) AS j
               WITH topic, j, t.concepts[j] AS c
               CREATE (topic)-[:HAS_CONCEPT]->(:Concept {id: c.id, name: c.name, definition: c.definition,
                                                        subject: $subject, grade: $grade, order: j})""",
            subject=subject["id"], id=ch["id"], name=ch["name"], grade=ch["grade"], number=ch["number"], topics=ch["topics"],
        )
    prereqs = [(c["id"], p) for ch in seed["chapters"] for t in ch["topics"] for c in t["concepts"] for p in c["prerequisites"]]
    for rel, pairs in (("PREREQUISITE", prereqs), ("RELATED_TO", related)):
        tx.run(f"UNWIND $pairs AS p MATCH (a:Concept {{id: p[0]}}), (b:Concept {{id: p[1]}}) MERGE (a)-[:{rel}]->(b)",
               pairs=[list(p) for p in pairs])


def related_pairs(ids: list[str], vectors: np.ndarray, linked: set[frozenset]) -> list[tuple[str, str]]:
    """Each concept's closest few concepts by meaning, when close enough and not already a prerequisite either way."""
    sims = vectors @ vectors.T
    np.fill_diagonal(sims, -1)
    pairs = set()
    for i, row in enumerate(sims):
        for j in np.argsort(row)[::-1][:RELATED_MAX]:
            if row[j] >= RELATED_MIN and frozenset((ids[i], ids[j])) not in linked:
                pairs.add(tuple(sorted((ids[i], ids[j]))))
    return sorted(pairs)


def main() -> None:
    settings = get_settings()
    seed = json.loads(SEED.read_text())
    embedder = Embedder(settings.embedding_model)
    subject = seed["subject"]["id"]

    concepts = [(ch, c) for ch in seed["chapters"] for t in ch["topics"] for c in t["concepts"]]
    concept_vectors = np.array(embedder.documents([f"{c['name']}: {c['definition']}" for _, c in concepts]))
    linked = {frozenset((c["id"], p)) for _, c in concepts for p in c["prerequisites"]}
    related = related_pairs([c["id"] for _, c in concepts], concept_vectors, linked)

    chroma = chromadb.HttpClient(host=settings.chroma_host, port=settings.chroma_port)
    fresh = {name: f"{name}_new" for name in (PASSAGES, CONCEPTS)}

    def drop(names) -> None:
        for name in names:
            if name in [c.name for c in chroma.list_collections()]:
                chroma.delete_collection(name)

    drop(fresh.values())  # left over from a run that failed
    try:
        space = {"hnsw": {"space": "cosine"}}
        concept_col = chroma.create_collection(fresh[CONCEPTS], configuration=space)
        concept_col.add(ids=[c["id"] for _, c in concepts], embeddings=concept_vectors.tolist(),
                        documents=[f"{c['name']}: {c['definition']}" for _, c in concepts],
                        metadatas=[{"grade": ch["grade"], "subject": subject, "chapter_id": ch["id"]} for ch, _ in concepts])

        passage_col = chroma.create_collection(fresh[PASSAGES], configuration=space)
        total = 0
        for ch in seed["chapters"]:
            parts = chunk(read_pages(DATA / "raw" / ch["source"]))
            passage_col.add(
                ids=[f"{ch['id']}-c{i:03d}" for i in range(len(parts))],
                embeddings=embedder.documents([p.text for p in parts]),
                documents=[p.text for p in parts],
                metadatas=[{
                    "grade": ch["grade"], "subject": subject, "chapter_id": ch["id"], "source_id": ch["id"],
                    "title": f"NCERT Science, Class {ch['grade']}", "chapter": f"{ch['number']}. {ch['name']}",
                    "page_range": str(p.first_page) if p.first_page == p.last_page else f"{p.first_page}-{p.last_page}",
                } for p in parts],
            )
            total += len(parts)
            print(f"{ch['id']}: {len(parts)} chunks", flush=True)

        # Every concept needs a vector, and every chapter some passages: a half-built copy must never go live.
        if concept_col.count() != len(concepts) or passage_col.count() != total or total < len(seed["chapters"]):
            raise RuntimeError(f"built {concept_col.count()} concept vectors for {len(concepts)} concepts and {passage_col.count()} passages")
        driver = GraphDatabase.driver(settings.neo4j_url, auth=(settings.neo4j_user, settings.neo4j_password.get_secret_value()))
        with driver.session() as session:
            for statement in filter(str.strip, SCHEMA.read_text().split(";")):
                session.run(statement)
            session.execute_write(load_graph, seed, related)
        driver.close()
    except Exception:
        drop(fresh.values())
        raise
    for name, temporary in fresh.items():
        drop([name])
        chroma.get_collection(temporary).modify(name=name)
    print(f"{len(seed['chapters'])} chapters, {len(concepts)} concepts, {len(linked)} prerequisite and "
          f"{len(related)} related links, {total} passages")


if __name__ == "__main__":
    main()
