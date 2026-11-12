"""App factory. Entry point: app.main:app (port 8002, internal network only)."""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator
from typing import Any, Callable

from fastapi import FastAPI

from app.api.v1 import health, transcribe
from app.config import Settings, get_settings
from app.engines.registry import ModelRegistry, default_factories
from app.errors import install_handlers
from app.jobs.runner import Runner
from app.jobs.store import JobStore
from app.pipeline.run import make_pipeline

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


def create_app(
    settings: Settings | None = None,
    factories: dict[str, Callable[[], Any]] | None = None,
) -> FastAPI:
    settings = settings or get_settings()

    @contextlib.asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        registry = ModelRegistry(factories if factories is not None else default_factories(settings))
        store = JobStore(settings.job_dir, settings.result_ttl_hours)
        store.load()
        runner = Runner(store, make_pipeline(settings, registry), settings.max_queue)
        app.state.settings, app.state.registry, app.state.store, app.state.runner = settings, registry, store, runner
        for name in settings.preload_names:
            registry.ensure_loading(name)
        runner.start()

        async def sweeper() -> None:
            while True:
                await asyncio.sleep(settings.sweep_interval_seconds)
                store.sweep()

        sweep_task = asyncio.create_task(sweeper())
        try:
            yield
        finally:
            sweep_task.cancel()
            await runner.stop()

    app = FastAPI(title="Mosaic Transcription Service", version="1.0.0-draft", lifespan=lifespan)
    install_handlers(app)
    app.include_router(health.router)
    app.include_router(transcribe.router)
    return app


app = create_app()
