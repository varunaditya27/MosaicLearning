"""The NDJSON stream every /generate/* call returns: numbered stage events, a heartbeat after 15 s of silence, and
exactly one terminal `result` or `error`. A client that goes away cancels the work."""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import AsyncIterator, Awaitable, Callable

from app.errors import problem
from app.llm.gemini import LLMUnavailable
from app.retrieval.types import RetrievalError

log = logging.getLogger(__name__)
HEARTBEAT_SECONDS = 15.0
Emit = Callable[[dict], None]


async def ndjson(work: Callable[[Emit], Awaitable[dict]], heartbeat: float = HEARTBEAT_SECONDS) -> AsyncIterator[bytes]:
    """Run `work`, which reports stages through `emit` and returns the result data, and stream it line by line.
    When the client disconnects, Starlette stops this generator and the `finally` cancels `work`, so no further
    language model calls are made."""
    queue: asyncio.Queue[dict] = asyncio.Queue()
    task = asyncio.create_task(work(queue.put_nowait))
    seq = 0

    def line(event: dict) -> bytes:
        nonlocal seq
        seq += 1
        return (json.dumps({**event, "seq": seq}, ensure_ascii=False) + "\n").encode()

    try:
        while not (task.done() and queue.empty()):
            getter = asyncio.ensure_future(queue.get())
            done, _ = await asyncio.wait({getter, task}, timeout=heartbeat, return_when=asyncio.FIRST_COMPLETED)
            if getter in done:
                yield line(getter.result())
            else:
                getter.cancel()
                if not done:
                    yield line({"event": "heartbeat"})
        try:
            yield line({"event": "result", "data": task.result()})
        except (LLMUnavailable, RetrievalError) as exc:
            yield line({"event": "error", "error": problem(503, "upstream_unavailable", str(exc) or None, retryable=True)})
        except Exception:
            log.exception("generation failed")
            yield line({"event": "error", "error": problem(500, "internal_error", retryable=True)})
    finally:
        task.cancel()
