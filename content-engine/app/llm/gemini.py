from __future__ import annotations

from typing import Any

import httpx
from google import genai
from google.genai import errors, types

from app.errors import AppError
from app.llm.base import BadOutput, LLMClient, Retry


class GeminiClient(LLMClient):
    def __init__(self, api_key: str, model: str, timeout: float, max_tokens: int, max_retries: int) -> None:
        super().__init__(max_retries)
        self.model = model
        self.max_tokens = max_tokens
        # http_options.timeout is in milliseconds.
        self.client = genai.Client(api_key=api_key, http_options=types.HttpOptions(timeout=int(timeout * 1000)))

    async def _complete(self, system: str, prompt: str, schema: dict[str, Any], name: str) -> str:
        response = await self.client.aio.models.generate_content(
            model=self.model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system,
                response_mime_type="application/json",
                response_json_schema=schema,
                max_output_tokens=self.max_tokens,
                temperature=0.4,
            ),
        )
        if not response.text:
            raise BadOutput("empty reply (possibly blocked or cut off)")
        return response.text

    def _classify(self, exc: Exception) -> Retry | AppError | BadOutput | None:
        if isinstance(exc, errors.APIError):
            code = exc.code
            if code in (429, 500, 502, 503, 504):
                return Retry()
            if code in (401, 403) or (code == 400 and "api key" in str(exc).lower()):
                return AppError(503, "upstream_unavailable", "LLM provider rejected the API key",
                                "Check GEMINI_API_KEY.", retryable=False)
            if code in (400, 404):
                return AppError(502, "generation_failed", "LLM provider rejected the request",
                                f"Gemini returned {code}; check GEMINI_MODEL.", retryable=False)
        if isinstance(exc, (httpx.TimeoutException, httpx.TransportError)):
            return Retry()
        return None
