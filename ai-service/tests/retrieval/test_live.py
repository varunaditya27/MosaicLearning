"""Against the real Neo4j and ChromaDB, after data/ingestion/load.py has run. Skipped unless LIVE=1:

    docker compose run --rm -e LIVE=1 ai-service python -m pytest -q tests/retrieval/test_live.py
"""

import os

import pytest
import pytest_asyncio

from app.config import Settings

# One event loop for the module, so the models load once and the driver stays on the loop that made it.
pytestmark = [pytest.mark.skipif(os.environ.get("LIVE") != "1", reason="needs the loaded stores and the models (LIVE=1)"),
              pytest.mark.asyncio(loop_scope="module")]


@pytest_asyncio.fixture(scope="module", loop_scope="module")
async def retriever():
    from app.main import make_retriever

    r, graph = await make_retriever(Settings())
    yield r
    await graph.close()


async def test_graph_reads(retriever):
    assert [s["id"] for s in await retriever.subjects(None)] == ["science"]
    tree = await retriever.browse("science", 7)
    assert len(tree["chapters"]) == 12 and tree["chapters"][9]["name"] == "Life Processes in Plants"
    ctx = await retriever.curriculum_context("ncert-cls7-science-photosynthesis")
    assert ctx.position.chapter.id == "ncert-cls7-science-ch10"
    assert "ncert-cls7-science-leaves-as-food-factories" in [p.id for p in ctx.prerequisites]


async def test_a_question_in_tamil_finds_the_chapter_and_cricket_finds_nothing(retriever):
    hits = await retriever.passages("தாவரங்கள் தங்கள் உணவை எப்படி தயாரிக்கின்றன?", [], "ta", 5)
    assert hits and hits[0].chapter.startswith("10. Life Processes in Plants")
    assert [h.score for h in hits] == sorted((h.score for h in hits), reverse=True)
    assert await retriever.passages("Who won the cricket world cup in 2011?", [], "en", 5) == []
    assert await retriever.find_concepts("Who won the cricket world cup in 2011?", None, None, 5) == []


async def test_concept_filter_restricts_passages(retriever):
    hits = await retriever.passages("How do plants make food?", ["ncert-cls10-science-ohms-law"], "en", 5)
    assert all(h.source_id == "ncert-cls10-science-ch11" for h in hits)
