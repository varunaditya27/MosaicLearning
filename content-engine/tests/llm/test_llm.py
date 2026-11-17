from __future__ import annotations

import json

import groq
import httpx
import pytest
from google.genai import errors as genai_errors

from app.config import Settings
from app.errors import AppError
from app.generate.models import QuizDraft, ScenePlan
from app.llm import build_llm
from app.llm.base import BadOutput, Retry, portable_schema
from app.llm.gemini import GeminiClient
from app.llm.groq import GroqClient
from app.llm.mock import _REPLIES
from tests.conftest import Scripted


def test_union_schema_uses_anyof_with_a_tagged_kind_in_every_variant():
    schema = portable_schema(ScenePlan)
    variants = schema["properties"]["scenes"]["items"]["anyOf"]
    assert len(variants) == 27 and "oneOf" not in json.dumps(schema) and "discriminator" not in json.dumps(schema)
    assert len(json.dumps(schema)) < 24_000  # Gemini accepts about 22 KB; providers reject schemas that repeat long lists such as the icon names
    assert {v["properties"]["kind"]["enum"][0] for v in variants} >= {"cycle", "steps", "fractions", "forces", "reaction", "atom", "molecule", "cell", "punnett", "circuit", "wave", "graph", "rays", "solid", "probability", "table", "particles", "pyramid"}


def test_portable_schema_is_flat_strict_and_ref_free():
    for model in (QuizDraft, ScenePlan):
        schema = portable_schema(model)
        text = json.dumps(schema)
        assert "$ref" not in text and "$defs" not in text and "minLength" not in text
        stack = [schema]
        while stack:
            node = stack.pop()
            for variant in node.get("anyOf", []):
                stack.append(variant)
            if node.get("type") == "object":
                assert node["additionalProperties"] is False
                assert sorted(node["required"]) == sorted(node["properties"])  # strict mode: all required
                stack.extend(node["properties"].values())
            if node.get("type") == "array":
                stack.append(node["items"])


def test_field_named_like_a_keyword_survives_filtering():
    # a property literally called "type" must not be mistaken for the JSON-schema keyword
    assert "type" in portable_schema(QuizDraft)["properties"]["questions"]["items"]["properties"]


async def test_invalid_json_is_retried_with_feedback():
    llm = Scripted(["not json", json.dumps(_REPLIES["TextDraft"])])
    out = await llm.generate_json("s", "p", __import__("app.generate.models", fromlist=["TextDraft"]).TextDraft)
    assert out.title == "The Water Cycle" and len(llm.calls) == 2


async def test_schema_violation_gives_up_with_generation_failed():
    from app.generate.models import TextDraft
    llm = Scripted(["{}"] * 5, max_retries=2)
    with pytest.raises(AppError) as e:
        await llm.generate_json("s", "p", TextDraft)
    assert e.value.code == "generation_failed" and e.value.retryable and len(llm.calls) == 3


async def test_transient_errors_retry_then_succeed(monkeypatch):
    from app.generate.models import TextDraft
    async def no_sleep(_): pass
    monkeypatch.setattr("app.llm.base.asyncio.sleep", no_sleep)
    llm = Scripted([RuntimeError("boom"), json.dumps(_REPLIES["TextDraft"])])
    llm.verdict = Retry()
    assert (await llm.generate_json("s", "p", TextDraft)).title


async def test_transient_errors_exhaust_to_upstream_unavailable(monkeypatch):
    from app.generate.models import TextDraft
    async def no_sleep(_): pass
    monkeypatch.setattr("app.llm.base.asyncio.sleep", no_sleep)
    llm = Scripted([RuntimeError("boom")] * 9, max_retries=2)
    llm.verdict = Retry()
    with pytest.raises(AppError) as e:
        await llm.generate_json("s", "p", TextDraft)
    assert e.value.code == "upstream_unavailable" and e.value.retryable and len(llm.calls) == 3


async def test_fatal_error_is_not_retried():
    from app.generate.models import TextDraft
    llm = Scripted([RuntimeError("bad key")])
    llm.verdict = AppError(503, "upstream_unavailable", "key")
    with pytest.raises(AppError):
        await llm.generate_json("s", "p", TextDraft)
    assert len(llm.calls) == 1


async def test_unknown_exception_becomes_generation_failed():
    from app.generate.models import TextDraft
    llm = Scripted([RuntimeError("???")])
    with pytest.raises(AppError) as e:
        await llm.generate_json("s", "p", TextDraft)
    assert e.value.code == "generation_failed" and not e.value.retryable


def test_gemini_error_mapping():
    c = GeminiClient("k", "m", 5, 100, 1)
    def api(code): return genai_errors.APIError(code, {"error": {"message": "x"}})
    assert isinstance(c._classify(api(429)), Retry)
    assert isinstance(c._classify(api(503)), Retry)
    assert c._classify(api(401)).code == "upstream_unavailable"
    assert c._classify(api(400)).code == "generation_failed"
    bad_key = genai_errors.APIError(400, {"error": {"message": "API key not valid. Please pass a valid API key."}})
    assert c._classify(bad_key).detail == "Check GEMINI_API_KEY."
    assert isinstance(c._classify(httpx.ConnectTimeout("t")), Retry)
    assert c._classify(ValueError()) is None


def test_groq_error_mapping():
    c = GroqClient("k", "m", 5, 100, 1, True)
    req = httpx.Request("POST", "https://x")
    def resp(code, headers=None): return httpx.Response(code, request=req, headers=headers or {})
    rl = groq.RateLimitError("rate", response=resp(429, {"retry-after": "7"}), body=None)
    assert c._classify(rl).delay == 7.0
    assert isinstance(c._classify(groq.InternalServerError("x", response=resp(500), body=None)), Retry)
    assert c._classify(groq.AuthenticationError("x", response=resp(401), body=None)).code == "upstream_unavailable"
    too_big = groq.APIStatusError("Request too large", response=resp(413), body=None)
    assert c._classify(too_big).code == "payload_too_large"
    bad = groq.BadRequestError("json_validate_failed", response=resp(400), body=None)
    assert isinstance(c._classify(bad), BadOutput)
    assert "GROQ_MODEL" in c._classify(groq.NotFoundError("no model", response=resp(404), body=None)).detail
    other = groq.BadRequestError("model not found", response=resp(400), body=None)
    assert c._classify(other).code == "generation_failed"


def test_env_selects_provider_and_validates(tmp_path):
    with pytest.raises(Exception):
        Settings(_env_file=None)  # LLM_PROVIDER has no default
    with pytest.raises(Exception):
        Settings(_env_file=None, llm_provider="gemini", gemini_api_key="k")  # model missing
    with pytest.raises(Exception):
        Settings(_env_file=None, llm_provider="groq")  # key missing
    with pytest.raises(Exception):
        Settings(_env_file=None, llm_provider="openai")
    g = build_llm(Settings(_env_file=None, llm_provider=" GEMINI ", gemini_api_key="k", gemini_model="m"))
    q = build_llm(Settings(_env_file=None, llm_provider="groq", groq_api_key="k"))
    assert isinstance(g, GeminiClient) and isinstance(q, GroqClient) and q.model == "openai/gpt-oss-120b"


def test_llm_max_retries_from_the_env_file_reaches_the_client(monkeypatch):
    from app.config import Settings
    from app.llm import build_llm
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    monkeypatch.setenv("GEMINI_MODEL", "test-model")
    monkeypatch.delenv("LLM_MAX_RETRIES", raising=False)
    assert Settings(_env_file=None).llm_max_retries == 5 and build_llm(Settings(_env_file=None)).max_retries == 5
    monkeypatch.setenv("LLM_MAX_RETRIES", "7")
    assert build_llm(Settings(_env_file=None)).max_retries == 7


@pytest.mark.parametrize("value", ["-1", "11", "many"])
def test_llm_max_retries_outside_zero_to_ten_is_refused(monkeypatch, value):
    from app.config import Settings
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    monkeypatch.setenv("LLM_MAX_RETRIES", value)
    with pytest.raises(Exception, match="llm_max_retries|LLM_MAX_RETRIES"):
        Settings(_env_file=None)

