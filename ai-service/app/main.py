"""App factory. Entry point: app.main:app (port 8001, internal to the compose network)."""

from __future__ import annotations

import contextlib
import logging
from collections.abc import AsyncIterator

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import JSONResponse

from app.config import Settings, get_settings
from app.curriculum.routes import router as curriculum
from app.errors import install_handlers
from app.generate.routes import router as generate
from app.llm.gemini import Gemini

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


async def make_retriever(settings: Settings):
    if settings.retriever == "fixture":
        from app.retrieval.fixture import FixtureRetriever
        return FixtureRetriever(), None
    # Imported here so the fixture mode needs neither torch nor the store clients.
    from app.retrieval.embedding import Embedder
    from app.retrieval.graph import Graph
    from app.retrieval.neo4j_chroma import Neo4jChromaRetriever
    from app.retrieval.translate import Translator
    from app.retrieval.vectors import Vectors

    graph = Graph(settings.neo4j_url, settings.neo4j_user, settings.neo4j_password.get_secret_value())
    retriever = Neo4jChromaRetriever(graph, Vectors(settings.chroma_host, settings.chroma_port),
                                     Embedder(settings.embedding_model),
                                     Translator(settings.translation_model, settings.translation_revision),
                                     settings.concept_threshold, settings.passage_threshold,
                                     settings.passage_floor, settings.concept_confirms)
    return retriever, graph


def create_app(settings: Settings | None = None, retriever=None, llm=None) -> FastAPI:
    settings = settings or get_settings()

    @contextlib.asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        graph = None
        app.state.settings = settings
        app.state.retriever = retriever
        if retriever is None:
            app.state.retriever, graph = await make_retriever(settings)
        key = settings.gemini_api_key
        app.state.llm = llm or (Gemini(key.get_secret_value(), settings.gemini_model, settings.llm_timeout_seconds,
                                       settings.llm_max_retries) if key and key.get_secret_value() else None)
        try:
            yield
        finally:
            if graph:
                await graph.close()

    app = FastAPI(title="Mosaic AI Service", version="1.0.0-draft", lifespan=lifespan)
    install_handlers(app)
    api = APIRouter(prefix="/api/v1")

    @api.get("/health", tags=["ops"])
    async def health(request: Request) -> JSONResponse:
        # Only the real retriever has outside stores to ask; the fixture retriever has none.
        ready = getattr(request.app.state.retriever, "ready", None)
        stores = await ready() if ready else {}
        up = all(stores.values())
        return JSONResponse({"status": "ok" if up else "degraded", **stores}, status_code=200 if up else 503)

    api.include_router(curriculum)
    api.include_router(generate)
    app.include_router(api)
    return app


app = create_app()
