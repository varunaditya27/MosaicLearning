from __future__ import annotations

from typing import Any

import groq

from app.errors import AppError
from app.llm.base import BadOutput, LLMClient, Retry


class GroqClient(LLMClient):
    def __init__(self, api_key: str, model: str, timeout: float, max_tokens: int, max_retries: int,
                 strict: bool) -> None:
        super().__init__(max_retries)
        self.model = model
        self.max_tokens = max_tokens
        self.strict = strict
        # Retries are handled in LLMClient so every provider behaves the same.
        self.client = groq.AsyncGroq(api_key=api_key, timeout=timeout, max_retries=0)

    async def _complete(self, system: str, prompt: str, schema: dict[str, Any], name: str) -> str:
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "system", "content": system}, {"role": "user", "content": prompt}],
            response_format={"type": "json_schema",
                             "json_schema": {"name": name, "strict": self.strict, "schema": schema}},
            max_completion_tokens=self.max_tokens,
            temperature=0.4,
        )
        choice = response.choices[0]
        if choice.finish_reason == "length":
            raise BadOutput("reply was cut off; make it shorter")
        if not choice.message.content:
            raise BadOutput("empty reply")
        return choice.message.content

    def _classify(self, exc: Exception) -> Retry | AppError | BadOutput | None:
        if isinstance(exc, groq.RateLimitError):
            header = exc.response.headers.get("retry-after")
            try:
                return Retry(float(header) if header else None)
            except ValueError:
                return Retry()
        if isinstance(exc, groq.APIStatusError) and exc.status_code == 413:
            return AppError(413, "payload_too_large", "Too large for this LLM plan",
                            "The request is bigger than Groq's per-minute token limit. Shorten the transcript "
                            "or use another provider.", retryable=False)
        if isinstance(exc, (groq.APIConnectionError, groq.APITimeoutError, groq.InternalServerError)):
            return Retry()
        if isinstance(exc, (groq.AuthenticationError, groq.PermissionDeniedError)):
            return AppError(503, "upstream_unavailable", "LLM provider rejected the API key",
                            "Check GROQ_API_KEY.", retryable=False)
        if isinstance(exc, groq.NotFoundError):
            return AppError(502, "generation_failed", "LLM provider rejected the request",
                            "Groq does not know this model; check GROQ_MODEL.", retryable=False)
        if isinstance(exc, groq.BadRequestError):
            if "json_validate_failed" in str(exc) or "does not match" in str(exc):
                return BadOutput("reply did not match the required JSON schema")
            return AppError(502, "generation_failed", "LLM provider rejected the request",
                            "Groq returned 400; check GROQ_MODEL and the schema.", retryable=False)
        return None
