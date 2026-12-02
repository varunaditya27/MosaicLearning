"""Tests run against a real PostgreSQL (the compose `db` service) in a throwaway database, not a mock."""

from __future__ import annotations

import json
import time

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from app.config import Settings, get_settings
from app.main import create_app
from app.models import Base

CSRF = {"X-Requested-With": "mosaic"}
SOURCE = {"transcript_text": "An invented lecture about plants.", "grade": 7, "subject": "science", "output_language": "en"}
TEST_DB = "mosaic_test"


@pytest.fixture(scope="session")
def database_url() -> str:
    admin_url = make_url(get_settings().database_url)
    admin = create_engine(admin_url, isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        conn.execute(text(f"DROP DATABASE IF EXISTS {TEST_DB} WITH (FORCE)"))
        conn.execute(text(f"CREATE DATABASE {TEST_DB}"))
    admin.dispose()
    url = admin_url.set(database=TEST_DB).render_as_string(hide_password=False)
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    engine.dispose()
    return url


class FakeEngine:
    """Stands in for the content engine: finished jobs are added by the test; a revision job finishes at once."""

    def __init__(self) -> None:
        self.jobs: dict[str, dict] = {}
        self.files: dict[str, bytes] = {}
        self.renders: list[dict] = []
        self.down = False
        self.lectures: dict[str, dict] = {}
        self.job_requests: list[dict] = []
        self.callers: list[str | None] = []

    def add_job(self, job_id: str, materials: list[dict], status: str = "completed", request: dict | None = SOURCE) -> None:
        self.jobs[job_id] = {"job_id": job_id, "status": status, "stage": "done", "formats": [m["format"] for m in materials],
                             **({"request": request} if request else {}),
                             **({"result": {"materials": materials}} if status == "completed" else {})}

    def lecture_routes(self, request: httpx.Request) -> httpx.Response | None:
        """A small lecture store: upload, list, get, transcript and delete, like the engine's."""
        path, method = request.url.path, request.method
        if not path.startswith("/api/v1/lectures"):
            return None
        parts = path.split("/")[4:]
        if method == "POST" and not parts:
            if b'filename="bad.txt"' in request.content:
                return httpx.Response(415, json={"code": "unsupported_media_type", "title": "Unsupported audio format"})
            lecture_id = f"lec_{len(self.lectures) + 1:04d}"
            self.lectures[lecture_id] = {"id": lecture_id, "title": "Plants", "status": "transcribed", "progress": 100,
                                         "model": "english", "language": "en", "transcript_edited": False,
                                         "generation_job_id": None, "results_save_failed": False, "created_at": "2026-11-29T00:00:00Z",
                                         "_text": "An invented lecture about plants."}
            return httpx.Response(202, json=self.public(lecture_id))
        if method == "GET" and not parts:
            return httpx.Response(200, json={"items": [self.public(i) for i in self.lectures]})
        lecture = self.lectures.get(parts[0])
        if lecture is None:
            return httpx.Response(404, json={"code": "not_found"})
        if len(parts) == 2 and parts[1] == "transcript":
            if method == "PUT":
                lecture["_text"] = json.loads(request.content)["text"]
                lecture["transcript_edited"] = True
            return httpx.Response(200, json={"original": None, "edited_text": None, "effective_text": lecture["_text"], "edited_at": None})
        if method == "DELETE":
            del self.lectures[parts[0]]
            return httpx.Response(204)
        return httpx.Response(200, json=self.public(parts[0]))

    def public(self, lecture_id: str) -> dict:
        return {k: v for k, v in self.lectures[lecture_id].items() if not k.startswith("_")}

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.callers.append(request.headers.get("x-mosaic-teacher"))
        if self.down:
            raise httpx.ConnectError("the engine is down")
        if (lecture := self.lecture_routes(request)) is not None:
            return lecture
        if request.url.path == "/api/v1/render/slides-pdf":
            self.renders.append(json.loads(request.content))
            return httpx.Response(200, content=b"%PDF-1.7 drawn deck", headers={"content-type": "application/pdf"})
        if request.method == "POST":
            from app.seed import NOTES, material
            body = json.loads(request.content)
            self.job_requests.append(body)
            job_id = f"made{len(self.job_requests)}"
            self.add_job(job_id, [material(f, NOTES) for f in body["formats"]], request=body)
            return httpx.Response(202, json={"job_id": job_id, "status": "queued"})
        if request.url.path in self.files:
            return httpx.Response(200, content=self.files[request.url.path])
        job = self.jobs.get(request.url.path.rsplit("/", 1)[-1])
        return httpx.Response(200, json=job) if job else httpx.Response(404, json={"code": "not_found"})


@pytest.fixture
def engine() -> FakeEngine:
    return FakeEngine()


ANSWER = {"format": "answer", "output_language": "en", "grounded": True, "concept_ids": ["ncert-cls7-science-photosynthesis"],
          "citations": [{"source_id": "ncert-cls7-science-ch10", "title": "NCERT Science, Class 7", "chunk_id": "c1"}],
          "review": {"passed": True, "scores": dict.fromkeys(("curriculum_alignment", "factual_accuracy", "completeness",
                                                              "age_appropriateness", "clarity", "language_quality"), 0.9),
                     "issues": [], "attempts": 1},
          "body": {"declined": False, "answer_md": "Plants make food in their leaves.", "suggested_concept_ids": []}}


class FakeAI:
    """Stands in for the AI service: curriculum reads answer from a small table; an answer streams fixed events."""

    def __init__(self) -> None:
        self.answer_requests: list[dict] = []
        self.generate_requests: list[tuple[str, dict]] = []
        self.down = False
        self.stream_error: dict | None = None
        self.generate_fails = False

    @staticmethod
    def material(fmt: str, body: dict) -> dict:
        payload = {"title": "Photosynthesis", "sections": [{"heading": "What it is", "body_md": "Plants make food."}]}
        if fmt == "quiz":
            payload = {"questions": [{"type": "true_false", "prompt": "Leaves are green.", "answer": True, "explanation": "Chlorophyll."}]}
        if fmt == "slides":
            payload = {"deck_title": "Photosynthesis", "slides": [{"title": "Leaves", "bullets": ["Light"], "explanation": "e",
                                                                  "example": "x", "question": "", "answer": ""}]}
        if body.get("revision") and "title" in payload:
            payload = {**payload, "title": "Revised: " + body["revision"]["feedback"]}
        return {**ANSWER, "format": fmt, "output_language": body["output_language"], "body": payload}

    def handler(self, request: httpx.Request) -> httpx.Response:
        if self.down:
            raise httpx.ConnectError("the AI service is down")
        path = request.url.path
        if path.startswith("/api/v1/generate/") and not path.endswith("/answer"):
            body = json.loads(request.content)
            kind = path.rsplit("/", 1)[1]
            self.generate_requests.append((kind, body))
            materials = [self.material(fmt, body) for fmt in (body["formats"] if kind == "lecture-materials" else [kind])]
            lines = [{"event": "curriculum.started"}, {"event": "content.started"},
                     {"event": "error", "error": {"type": "about:blank", "title": "Generation failed", "status": 502,
                                                  "code": "generation_failed", "retryable": True}} if self.generate_fails
                     else {"event": "result", "data": {"materials": materials}}]
            return httpx.Response(200, content="".join(json.dumps({**e, "seq": i + 1}) + "\n" for i, e in enumerate(lines)).encode())
        if path == "/api/v1/generate/answer":
            self.answer_requests.append(json.loads(request.content))
            events = [{"event": "curriculum.started"}, {"event": "curriculum.done"}, {"event": "content.started"}]
            events.append({"event": "error", "error": self.stream_error} if self.stream_error else
                          {"event": "result", "data": {"materials": [ANSWER]}})
            lines = "".join(json.dumps({**e, "seq": i + 1}) + "\n" for i, e in enumerate(events))
            return httpx.Response(200, content=lines.encode(), headers={"content-type": "application/x-ndjson"})
        if path == "/api/v1/curriculum/sources/ncert-cls7-science-ch10":
            return httpx.Response(200, json={"source_id": "ncert-cls7-science-ch10", "page_count": 20, "first_page": 141})
        if path == "/api/v1/curriculum/sources/ncert-cls7-science-ch10/pdf":
            return httpx.Response(200, content=b"%PDF-1.7 chapter", headers={"content-type": "application/pdf"})
        if path.startswith("/api/v1/curriculum/sources/"):
            return httpx.Response(404, json={"type": "about:blank", "title": "Not found", "status": 404, "code": "not_found",
                                             "retryable": False})
        if path == "/api/v1/curriculum/subjects":
            return httpx.Response(200, json={"items": [{"id": "science", "name": "Science", "grades": [6, 7, 8, 9, 10]}]})
        if path.startswith("/api/v1/curriculum/context/"):
            if path.endswith("/no-such-concept"):
                return httpx.Response(404, json={"type": "about:blank", "title": "Not found", "status": 404,
                                                 "code": "not_found", "retryable": False})
            return httpx.Response(200, json={"concept": {"id": path.rsplit("/", 1)[1], "name": "Photosynthesis",
                                                         "subject": "science", "grade": 7}})
        return httpx.Response(200, json={"items": [], "query": dict(request.url.params)})


@pytest.fixture
def ai() -> FakeAI:
    return FakeAI()


def wait_for_job(c: TestClient, job_id: str) -> dict:
    for _ in range(300):
        job = c.get(f"/api/v1/jobs/{job_id}/status").json()
        if job["status"] in ("completed", "failed", "cancelled"):
            return job
        time.sleep(0.02)
    raise AssertionError("the job did not finish")


@pytest.fixture
def client(database_url: str, engine: FakeEngine, ai: FakeAI, tmp_path):
    settings = Settings(database_url=database_url, cookie_secure=False, job_poll_seconds=0.01, materials_dir=tmp_path)  # TestClient talks plain http
    app = create_app(settings, httpx.MockTransport(engine.handler), httpx.MockTransport(ai.handler))
    with TestClient(app, headers=CSRF) as c:
        yield c
        engine = create_engine(database_url)
        with engine.begin() as conn:
            conn.execute(text("TRUNCATE users, login_failures CASCADE"))
        engine.dispose()


def make_client(app_client: TestClient) -> TestClient:
    """A second browser: the same app, its own cookies."""
    return TestClient(app_client.app, headers=CSRF)


def register(c: TestClient, role: str, email: str | None = None) -> dict:
    email = email or f"{role}@example.com"
    r = c.post("/api/v1/auth/register", json={"email": email, "password": "mosaic123", "display_name": role.title(), "role": role})
    assert r.status_code == 201, r.text
    return r.json()
