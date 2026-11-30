"""Neo4j reads. The graph: (Subject)-[:HAS_CHAPTER]->(Chapter)-[:HAS_TOPIC]->(Topic)-[:HAS_CONCEPT]->(Concept), plus
(Concept)-[:PREREQUISITE]->(Concept it needs first), [:RELATED_TO] and [:CROSS_SUBJECT_LINK] between concepts."""

from __future__ import annotations

import asyncio
from typing import Any

from neo4j import AsyncGraphDatabase, NotificationDisabledClassification, RoutingControl

def concept(v: str) -> str:
    return f"{{id: {v}.id, name: {v}.name, definition: {v}.definition, subject: {v}.subject, grade: {v}.grade}}"


SUBJECTS = """
MATCH (s:Subject)-[:HAS_CHAPTER]->(ch:Chapter)
WITH s, collect(DISTINCT ch.grade) AS grades
WHERE $grade IS NULL OR $grade IN grades
RETURN s.id AS id, s.name AS name, grades ORDER BY name
"""

BROWSE = """
MATCH (s:Subject {id: $subject})
OPTIONAL MATCH (s)-[:HAS_CHAPTER]->(ch:Chapter {grade: $grade})
WITH s, ch ORDER BY ch.number
WITH s, ch, COLLECT {
  MATCH (ch)-[:HAS_TOPIC]->(t:Topic) WITH t ORDER BY t.order
  RETURN {id: t.id, name: t.name, concepts: COLLECT {
    MATCH (t)-[:HAS_CONCEPT]->(c:Concept) WITH c ORDER BY c.order RETURN {id: c.id, name: c.name}
  }}
} AS topics
RETURN {id: s.id, name: s.name} AS subject,
  collect(CASE WHEN ch IS NULL THEN null ELSE {id: ch.id, name: ch.name, topics: topics} END) AS chapters
"""

CONTEXT = f"""
MATCH (s:Subject)-[:HAS_CHAPTER]->(ch:Chapter)-[:HAS_TOPIC]->(t:Topic)-[:HAS_CONCEPT]->(c:Concept {{id: $id}})
RETURN {concept("c")} AS concept,
  {{subject: {{id: s.id, name: s.name}}, chapter: {{id: ch.id, name: ch.name}}, topic: {{id: t.id, name: t.name}}}} AS position,
  COLLECT {{ MATCH (c)-[:PREREQUISITE]->(p:Concept) WHERE $grade IS NULL OR p.grade <= $grade
            WITH p ORDER BY p.grade, p.id RETURN {concept("p")} }} AS prerequisites,
  COLLECT {{ MATCH (c)-[:RELATED_TO]-(r:Concept) WITH DISTINCT r ORDER BY r.id RETURN {concept("r")} }} AS related_concepts,
  COLLECT {{ MATCH (c)-[:CROSS_SUBJECT_LINK]-(x:Concept) WITH DISTINCT x ORDER BY x.id RETURN {concept("x")} }} AS cross_subject_concepts
"""

CONCEPTS = f"MATCH (c:Concept) WHERE c.id IN $ids RETURN {concept('c')} AS concept"
CHAPTERS_OF = "MATCH (ch:Chapter)-[:HAS_TOPIC]->(:Topic)-[:HAS_CONCEPT]->(c:Concept) WHERE c.id IN $ids RETURN DISTINCT ch.id AS id"


# The longest a person waits for the graph. The driver's own limits (60 s for a connection, 30 s of retries, and none at all
# for looking up the name of a stopped container, which took 8 s each time) left a chat question hanging for nearly a
# minute when Neo4j was down. Every query is cut off here instead, whatever the driver is doing.
QUERY_SECONDS = 6.0


class Graph:
    def __init__(self, url: str, user: str, password: str) -> None:
        # "Relationship type CROSS_SUBJECT_LINK does not exist" came back with every context lookup (there is one subject so
        # far) and buried real warnings; the other kinds of warning stay on.
        self.driver = AsyncGraphDatabase.driver(url, auth=(user, password), notifications_disabled_classifications=[
            NotificationDisabledClassification.UNRECOGNIZED])

    async def close(self) -> None:
        await self.driver.close()

    async def _read(self, query: str, **params: Any) -> list[dict]:
        result = await asyncio.wait_for(self.driver.execute_query(query, params, routing_=RoutingControl.READ), QUERY_SECONDS)
        return [record.data() for record in result.records]

    async def subjects(self, grade: int | None) -> list[dict]:
        return [row | {"grades": sorted(row["grades"])} for row in await self._read(SUBJECTS, grade=grade)]

    async def browse(self, subject: str, grade: int) -> dict | None:
        rows = await self._read(BROWSE, subject=subject, grade=grade)
        return rows[0] if rows else None

    async def context(self, concept_id: str, grade: int | None) -> dict | None:
        rows = await self._read(CONTEXT, id=concept_id, grade=grade)
        return rows[0] if rows else None

    async def concepts(self, ids: list[str]) -> dict[str, dict]:
        return {row["concept"]["id"]: row["concept"] for row in await self._read(CONCEPTS, ids=ids)}

    async def chapters_of(self, concept_ids: list[str]) -> list[str]:
        return [row["id"] for row in await self._read(CHAPTERS_OF, ids=concept_ids)]
