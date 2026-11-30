"""A Neo4j that is down must fail a request in seconds. The driver's own defaults retry for 30 s and wait up to 60 s for a
connection, which left a chat question hanging for nearly a minute before it reported "unavailable"."""

import asyncio
import time

import pytest

from app.retrieval import graph as graph_module
from app.retrieval.graph import Graph
from app.retrieval.neo4j_chroma import Neo4jChromaRetriever
from app.retrieval.types import RetrievalError

LIMIT_SECONDS = 10


@pytest.fixture
async def graph():
    g = Graph("bolt://127.0.0.1:1", "neo4j", "unused")  # nothing listens on port 1
    yield g
    await g.close()


async def test_a_down_graph_fails_fast(graph):
    started = time.monotonic()
    with pytest.raises(Exception):
        await graph.subjects(None)
    assert time.monotonic() - started < LIMIT_SECONDS


async def test_a_query_that_hangs_is_cut_off(graph, monkeypatch):
    """A stopped container's name takes the resolver about 8 s to fail, and the driver's own timeouts do not cover it."""
    async def hang(*args, **kwargs):
        await asyncio.sleep(60)

    monkeypatch.setattr(graph.driver, "execute_query", hang)
    monkeypatch.setattr(graph_module, "QUERY_SECONDS", 0.2)
    started = time.monotonic()
    with pytest.raises(TimeoutError):
        await graph.subjects(None)
    assert time.monotonic() - started < 2


async def test_the_retriever_reports_it_as_unavailable_not_as_a_crash(graph):
    retriever = Neo4jChromaRetriever(graph, None, None, None, 0.5, 0.5, 0.5, 0.5)
    started = time.monotonic()
    with pytest.raises(RetrievalError):
        await retriever.curriculum_context("ncert-cls7-science-photosynthesis")
    assert time.monotonic() - started < LIMIT_SECONDS
