"""App factory. Entry point: app.main:app (port 8000, behind the Next.js /api proxy)."""

from __future__ import annotations

import contextlib
import logging
from collections.abc import AsyncIterator

import httpx
from fastapi import FastAPI

from app.api.v1 import router
from app.clients.ai import AiClient
from app.clients.engine import EngineClient
from app.config import Settings, get_settings
from app.db import make_sessionmaker
from app.errors import install_handlers
from app.services.revisions import recover

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


def create_app(settings: Settings | None = None, engine_transport: httpx.BaseTransport | None = None,
               ai_transport: httpx.BaseTransport | None = None) -> FastAPI:
    settings = settings or get_settings()

    @contextlib.asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine, sessions = make_sessionmaker(settings.database_url)
        generation = EngineClient(settings.engine_url, engine_transport)
        ai = AiClient(settings.ai_service_url, ai_transport)
        app.state.settings, app.state.sessions, app.state.engine, app.state.ai = settings, sessions, generation, ai
        recover(sessions)
        try:
            yield
        finally:
            generation.close()
            ai.close()
            engine.dispose()

    app = FastAPI(title="Mosaic Backend", version="1.0.0-draft", lifespan=lifespan)
    install_handlers(app)
    app.include_router(router)
    return app


app = create_app()
