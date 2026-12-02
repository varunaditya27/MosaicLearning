"""ChromaDB reads. Two collections, both cosine distance over normalised Qwen3 vectors:
`passages` (textbook chunks) and `concepts` (one entry per concept: its name and definition)."""

from __future__ import annotations

from typing import Any

import chromadb

PASSAGES, CONCEPTS = "passages", "concepts"


class Vectors:
    def __init__(self, host: str, port: int) -> None:
        self.host, self.port = host, port
        self.client: Any = None

    async def _connect(self) -> Any:
        # Connected on first use, so the service starts even while ChromaDB is still coming up.
        if self.client is None:
            self.client = await chromadb.AsyncHttpClient(host=self.host, port=self.port)
        return self.client

    async def heartbeat(self) -> None:
        await (await self._connect()).heartbeat()

    async def nearest(self, collection: str, vector: list[float], k: int, where: dict | None) -> list[dict]:
        """The `k` closest entries, closest first, each with `id`, `document`, `metadata` and `score` (cosine similarity)."""
        col = await (await self._connect()).get_collection(collection)
        found = await col.query(query_embeddings=[vector], n_results=k, where=where or None,
                                include=["documents", "metadatas", "distances"])
        return [
            {"id": i, "document": d, "metadata": m, "score": 1 - dist}
            for i, d, m, dist in zip(found["ids"][0], found["documents"][0], found["metadatas"][0], found["distances"][0])
        ]


def where(**equals: Any) -> dict | None:
    """Chroma takes one condition as {field: value} and several as {"$and": [...]}; None values are left out."""
    terms = [{k: v} for k, v in equals.items() if v is not None]
    return None if not terms else terms[0] if len(terms) == 1 else {"$and": terms}
