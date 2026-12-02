from __future__ import annotations

from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.retrieval.fixture import FixtureRetriever


class Stores(FixtureRetriever):
    def __init__(self, neo4j: bool, chroma: bool) -> None:
        self.state = {"neo4j": neo4j, "chroma": chroma}

    async def ready(self) -> dict[str, bool]:
        return self.state


def health(retriever):
    with TestClient(create_app(Settings(retriever="fixture", gemini_api_key=None), retriever=retriever)) as c:
        return c.get("/api/v1/health")


def test_health_is_ok_when_every_store_answers():
    r = health(Stores(True, True))
    assert r.status_code == 200 and r.json() == {"status": "ok", "neo4j": True, "chroma": True}


def test_health_says_which_store_is_down():
    r = health(Stores(True, False))
    assert r.status_code == 503 and r.json() == {"status": "degraded", "neo4j": True, "chroma": False}


def test_the_fixture_retriever_has_no_stores_to_check():
    r = health(FixtureRetriever())
    assert r.status_code == 200 and r.json() == {"status": "ok"}
