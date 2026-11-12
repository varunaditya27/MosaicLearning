from __future__ import annotations

from app.config import Settings
from app.llm.base import LLMClient


def build_llm(s: Settings) -> LLMClient:
    """The only place that reads LLM_PROVIDER."""
    if s.llm_provider == "gemini":
        from app.llm.gemini import GeminiClient
        return GeminiClient(s.gemini_api_key.get_secret_value(), s.gemini_model, s.llm_timeout_seconds,
                            s.llm_max_output_tokens, s.llm_max_retries)
    if s.llm_provider == "groq":
        from app.llm.groq import GroqClient
        return GroqClient(s.groq_api_key.get_secret_value(), s.groq_model, s.llm_timeout_seconds,
                          s.llm_max_output_tokens, s.llm_max_retries, s.groq_strict_schema)
    from app.llm.mock import MockClient
    return MockClient()
