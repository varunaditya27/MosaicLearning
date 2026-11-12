from __future__ import annotations

import asyncio
import logging
import random
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, TypeVar

from pydantic import BaseModel, ConfigDict, ValidationError

from app.errors import AppError

log = logging.getLogger(__name__)

# Keywords every provider's constrained decoder accepts. Everything else (lengths, patterns,
# defaults) is enforced by our own pydantic validation instead, so a provider never rejects a schema.
# Tagged unions (a "kind" field choosing between object shapes) are sent as anyOf.
_PORTABLE_KEYS = {"type", "properties", "required", "additionalProperties", "items", "enum", "description", "anyOf"}


class Draft(BaseModel):
    """Base for every model the LLM must fill in: no extras, no defaults, so all fields are required."""

    model_config = ConfigDict(extra="forbid")


T = TypeVar("T", bound=Draft)


def portable_schema(model: type[BaseModel]) -> dict[str, Any]:
    raw = model.model_json_schema()
    defs = raw.get("$defs", {})

    def walk(node: Any) -> Any:
        if isinstance(node, list):
            return [walk(n) for n in node]
        if not isinstance(node, dict):
            return node
        if "$ref" in node:
            return walk(defs[node["$ref"].rsplit("/", 1)[-1]])
        node = dict(node)
        if "oneOf" in node:  # pydantic writes tagged unions as oneOf plus a discriminator; providers take anyOf
            node["anyOf"] = node.pop("oneOf")
        if "const" in node:
            node["enum"] = [node.pop("const")]
        out = {}
        for key, value in node.items():
            if key not in _PORTABLE_KEYS:
                continue
            # "properties" maps user field names to schemas; never filter those names.
            out[key] = {k: walk(v) for k, v in value.items()} if key == "properties" else walk(value)
        return out

    return walk(raw)


@dataclass
class Retry:
    """How a provider exception should be treated."""

    delay: float | None = None  # seconds to wait if known (e.g. Retry-After)


class BadOutput(Exception):
    """The provider answered, but not with usable JSON."""


class LLMClient(ABC):
    def __init__(self, max_retries: int) -> None:
        self.max_retries = max_retries

    @abstractmethod
    async def _complete(self, system: str, prompt: str, schema: dict[str, Any], name: str) -> str:
        """One provider call returning the raw JSON text. Raise BadOutput for empty/blocked answers."""

    @abstractmethod
    def _classify(self, exc: Exception) -> Retry | AppError | BadOutput | None:
        """Retry for transient faults, AppError for fatal ones, BadOutput for invalid JSON, None if unknown."""

    async def generate_json(self, system: str, prompt: str, model: type[T]) -> T:
        schema = portable_schema(model)
        attempt_prompt = prompt
        transient = 0
        bad = 0
        while True:
            try:
                raw = await self._complete(system, attempt_prompt, schema, model.__name__)
                return model.model_validate_json(raw)
            except ValidationError as exc:
                problem = _summarise(exc)
            except BadOutput as exc:
                problem = str(exc) or "empty reply"
            except AppError:
                raise
            except Exception as exc:  # provider SDK errors
                verdict = self._classify(exc)
                if isinstance(verdict, AppError):
                    raise verdict from exc
                if isinstance(verdict, BadOutput):
                    problem = str(verdict) or "invalid reply"
                elif isinstance(verdict, Retry):
                    transient += 1
                    if transient > self.max_retries:
                        raise AppError(
                            503, "upstream_unavailable", "LLM provider unavailable",
                            "The LLM provider kept failing; try again later.", retryable=True,
                        ) from exc
                    wait = verdict.delay if verdict.delay is not None else min(2 ** transient, 20) + random.random()
                    log.warning("LLM transient error (%s); retry %d in %.1fs", type(exc).__name__, transient, wait)
                    await asyncio.sleep(min(wait, 60))
                    continue
                else:
                    raise AppError(
                        502, "generation_failed", "LLM call failed",
                        f"Unexpected provider error: {type(exc).__name__}.", retryable=False,
                    ) from exc
            bad += 1
            if bad > self.max_retries:
                raise AppError(
                    502, "generation_failed", "LLM returned invalid output",
                    f"No valid output after {bad} tries. Last problem: {problem}"[:500], retryable=True,
                )
            log.warning("LLM invalid output (%s); retry %d", problem[:120], bad)
            attempt_prompt = (
                f"{prompt}\n\nYour previous reply was rejected: {problem}\n"
                "Reply again with the corrected JSON only."
            )


def _summarise(exc: ValidationError) -> str:
    parts = []
    for err in exc.errors()[:5]:
        loc = ".".join(str(p) for p in err["loc"]) or "(root)"
        parts.append(f"{loc}: {err['msg']}")
    return "; ".join(parts)
