"""The language model client: one JSON-shaped reply per call, retried when Gemini is busy."""

from __future__ import annotations

import asyncio
import logging
import re
from typing import TypeVar

import httpx
from google import genai
from google.genai import errors, types
from pydantic import BaseModel, ValidationError

log = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)
RETRY_DELAY = re.compile(r"retryDelay'?\"?:\s*'?\"?(\d+(?:\.\d+)?)s")


class LLMUnavailable(Exception):
    """Gemini could not be reached or kept failing. Callers map it to `upstream_unavailable`."""


class Gemini:
    def __init__(self, api_key: str, model: str, timeout: float, max_retries: int) -> None:
        self.model, self.max_retries = model, max_retries
        # http_options.timeout is in milliseconds.
        self.client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=int(timeout * 1000)))

    async def json(self, system: str, prompt: str, shape: type[T], temperature: float = 0.3) -> T:
        """Ask for a reply that matches `shape`. A busy provider or a reply that breaks the shape is retried with backoff."""
        config = types.GenerateContentConfig(system_instruction=system, response_mime_type="application/json",
                                             response_json_schema=shape.model_json_schema(), temperature=temperature)
        for attempt in range(1, self.max_retries + 1):
            wait = 2.0**attempt
            try:
                response = await self.client.aio.models.generate_content(model=self.model, contents=prompt, config=config)
                return shape.model_validate_json(response.text or "")
            except ValidationError:
                log.warning("reply did not match %s (attempt %d)", shape.__name__, attempt)
            except errors.APIError as exc:
                if exc.code not in (429, 500, 502, 503, 504):
                    raise LLMUnavailable(f"Gemini rejected the request ({exc.code}).") from None
                # A 429 says how long to wait (the free tier allows 15 requests a minute per model).
                if delay := RETRY_DELAY.search(str(exc)):
                    wait = max(wait, float(delay[1]) + 1)
                log.warning("Gemini busy (%s, attempt %d, waiting %.0f s)", exc.code, attempt, wait)
            except (httpx.TimeoutException, httpx.TransportError):
                log.warning("Gemini not reachable (attempt %d)", attempt)
            if attempt < self.max_retries:
                await asyncio.sleep(wait)
        raise LLMUnavailable("Gemini did not give a usable reply.")
