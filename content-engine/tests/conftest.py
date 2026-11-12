from __future__ import annotations

import json
from typing import Any

import pytest

from app.config import Settings
from app.errors import AppError
from app.llm.base import BadOutput, LLMClient, Retry
from app.llm.mock import _REPLIES


class Scripted(LLMClient):
    """Returns queued replies (str) or raises queued exceptions; falls back to the mock reply per schema."""

    def __init__(self, queue: list | None = None, max_retries: int = 2) -> None:
        super().__init__(max_retries)
        self.queue = list(queue or [])
        self.calls: list[str] = []
        self.verdict: Retry | AppError | BadOutput | None = None

    async def _complete(self, system: str, prompt: str, schema: dict[str, Any], name: str) -> str:
        self.calls.append(name)
        if self.queue:
            item = self.queue.pop(0)
            if isinstance(item, Exception):
                raise item
            return item
        return json.dumps(_REPLIES[name])

    def _classify(self, exc: Exception):
        return self.verdict


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(_env_file=None, llm_provider="mock", data_dir=tmp_path)
