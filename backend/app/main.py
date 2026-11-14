"""App factory. Entry point: app.main:app (port 8000, behind the Next.js /api proxy)."""

from __future__ import annotations

import contextlib
import logging
from collections.abc import AsyncIterator

from fastapi import FastAPI

from app.api.v1 import router
from app.config import Settings, get_settings
from app.db import make_sessionmaker
from app.errors import install_handlers

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @contextlib.asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        engine, sessions = make_sessionmaker(settings.database_url)
        app.state.settings, app.state.sessions = settings, sessions
        try:
            yield
        finally:
            engine.dispose()

    app = FastAPI(title="Mosaic Backend", version="1.0.0-draft", lifespan=lifespan)
    install_handlers(app)
    app.include_router(router)
    return app


app = create_app()
