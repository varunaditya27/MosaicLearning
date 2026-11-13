"""Offline tests for the bridge. Upstreams are faked with httpx.MockTransport; the transcript replays
contracts/fixtures/transcription/result.json (fictional data)."""

from __future__ import annotations

import json
import time
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import Settings

REPO = Path(__file__).resolve().parents[4]
FIXTURE = json.loads((REPO / "contracts/fixtures/transcription/result.json").read_text())

MATERIALS = [
    {"format": "notes", "output_language": "en", "grounded": False, "concept_ids": [], "citations": [],
     "review": {"passed": True, "attempts": 1, "issues": [],
                "scores": {k: 0.9 for k in ("curriculum_alignment", "factual_accuracy", "completeness",
                                             "age_appropriateness", "clarity", "language_quality")}},
     "body": {"title": "Photosynthesis", "sections": [{"heading": "Idea", "body_md": "Plants make food."}]}},
    {"format": "slides", "output_language": "en", "grounded": False, "concept_ids": [], "citations": [],
     "review": {"passed": False, "attempts": 3, "issues": [{"criterion": "clarity", "message": "x"}],
                "scores": {k: 0.5 for k in ("curriculum_alignment", "factual_accuracy", "completeness",
                                             "age_appropriateness", "clarity", "language_quality")}},
     "body": {"deck_title": "Deck", "slides": [], "pdf_url": "/api/v1/jobs/job_1/files/slides.pdf"}},
]


class FakeTranscription:
    def __init__(self, polls_before_done: int = 1, submit_status: int = 202) -> None:
        self.requests: list[tuple[str, str, dict | None]] = []
        self.polls = 0
        self.polls_before_done = polls_before_done
        self.submit_status = submit_status
        self.deleted: list[str] = []

    def __call__(self, req: httpx.Request) -> httpx.Response:
        body = json.loads(req.content) if req.content else None
        self.requests.append((req.method, req.url.path, body))
        path = req.url.path
        if req.method == "POST" and path == "/api/v1/transcribe":
            if self.submit_status != 202:
                return httpx.Response(self.submit_status, json={
                    "type": "about:blank", "title": "Not found", "status": self.submit_status,
                    "code": "not_found", "retryable": False})
            return httpx.Response(202, json={"job_id": "transcribe_job_1", "lecture_id": body["lecture_id"],
                                             "status": "queued"})
        if req.method == "GET" and path == "/api/v1/transcribe/transcribe_job_1":
            self.polls += 1
            done = self.polls > self.polls_before_done
            return httpx.Response(200, json={"job_id": "transcribe_job_1", "lecture_id": "x",
                                             "status": "completed" if done else "processing",
                                             "progress": 100 if done else 40})
        if req.method == "GET" and path == "/api/v1/transcribe/transcribe_job_1/result":
            return httpx.Response(200, json=FIXTURE)
        if req.method == "DELETE":
            self.deleted.append(path)
            return httpx.Response(204)
        return httpx.Response(404, json={"code": "not_found"})


class FakeEngine:
    def __init__(self) -> None:
        self.created: list[dict] = []
        self.polls = 0

    def __call__(self, req: httpx.Request) -> httpx.Response:
        path = req.url.path
        if req.method == "POST" and path == "/api/v1/jobs":
            self.created.append(json.loads(req.content))
            return httpx.Response(202, json={"job_id": "job_1", "status": "queued", "stage": "starting"})
        if req.method == "GET" and path == "/api/v1/jobs/job_1":
            self.polls += 1
            if self.polls < 2:
                return httpx.Response(200, json={"job_id": "job_1", "status": "running", "stage": "writing"})
            return httpx.Response(200, json={"job_id": "job_1", "status": "completed", "stage": "done",
                                             "result": {"materials": json.loads(json.dumps(MATERIALS))}})
        if req.method == "GET" and path == "/api/v1/jobs/job_1/files/slides.pdf":
            return httpx.Response(200, content=b"%PDF-fake", headers={"content-type": "application/pdf"})
        return httpx.Response(404, json={"code": "not_found"})


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(storage_path=tmp_path / "storage", poll_interval_seconds=0.01)


def _client(settings: Settings, t: FakeTranscription, e: FakeEngine) -> TestClient:
    app = create_app(settings, httpx.MockTransport(t), httpx.MockTransport(e))
    return TestClient(app)


def _wait(client: TestClient, lecture_id: str, status: str, timeout: float = 3.0) -> dict:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        view = client.get(f"/api/demo/lectures/{lecture_id}").json()
        if view["status"] == status:
            return view
        time.sleep(0.02)
    raise AssertionError(f"lecture never reached {status}: {view}")


def _upload(client: TestClient, **form: str) -> httpx.Response:
    data = {"model": "english", "language": "en", "title": "Fictional lecture"} | form
    return client.post("/api/demo/lectures", data=data,
                       files={"audio": ("clip.wav", b"RIFFfake-audio", "audio/wav")})


def test_full_flow(settings: Settings) -> None:
    t, e = FakeTranscription(), FakeEngine()
    with _client(settings, t, e) as client:
        resp = _upload(client)
        assert resp.status_code == 202
        lecture = resp.json()
        assert lecture["status"] == "transcribing"

        # Audio staged under STORAGE_PATH; the service receives the contract path.
        staged = settings.storage_path / "lectures" / "tch_demo" / f"{lecture['id']}.wav"
        assert staged.read_bytes() == b"RIFFfake-audio"
        submit = next(b for m, p, b in t.requests if m == "POST")
        assert submit == {"lecture_id": lecture["id"],
                          "audio_path": f"/storage/lectures/tch_demo/{lecture['id']}.wav",
                          "model": "english", "language": "en", "speaker_detection": True}

        view = _wait(client, lecture["id"], "transcribed")
        assert view["quality_flag"] == "good" and view["duration_seconds"] == 1245

        # No auto-start: nothing was sent to the engine yet.
        assert e.created == []

        tr = client.get(f"/api/demo/lectures/{lecture['id']}/transcript").json()
        assert tr["effective_text"] == FIXTURE["transcription"]["full_text"]

        edited = client.put(f"/api/demo/lectures/{lecture['id']}/transcript",
                            json={"text": "Edited fictional text."}).json()
        assert edited["effective_text"] == "Edited fictional text."
        assert edited["original"] == FIXTURE

        gen = client.post(f"/api/demo/lectures/{lecture['id']}/generate",
                          json={"grade": 7, "subject": "science", "output_language": "en",
                                "formats": ["notes", "slides"]})
        assert gen.status_code == 202, gen.text
        assert e.created == [{"transcript_text": "Edited fictional text.", "grade": 7, "subject": "science",
                              "output_language": "en", "formats": ["notes", "slides"]}]

        _wait(client, lecture["id"], "ready")
        mats = client.get(f"/api/demo/lectures/{lecture['id']}/materials").json()
        assert [m["format"] for m in mats["materials"]] == ["notes", "slides"]
        pdf_url = mats["materials"][1]["body"]["pdf_url"]
        assert pdf_url == f"/api/demo/lectures/{lecture['id']}/files/slides.pdf"

        pdf = client.get(pdf_url)
        assert pdf.status_code == 200 and pdf.content == b"%PDF-fake"

        assert client.delete(f"/api/demo/lectures/{lecture['id']}").status_code == 204
        assert not staged.exists()
        assert "/api/v1/transcribe/transcribe_job_1" in t.deleted
        assert client.get(f"/api/demo/lectures/{lecture['id']}").status_code == 404


@pytest.mark.parametrize("form", [
    {"model": "english", "language": "hi"},
    {"model": "indic", "language": "en"},
    {"model": "english", "language": "en", "engine": "indic-conformer"},
    {"model": "other", "language": "en"},
])
def test_upload_validation(settings: Settings, form: dict) -> None:
    with _client(settings, FakeTranscription(), FakeEngine()) as client:
        resp = _upload(client, **form)
        assert resp.status_code == 400
        assert resp.headers["content-type"].startswith("application/problem+json")
        assert resp.json()["code"] == "validation_failed"


def test_bad_extension(settings: Settings) -> None:
    with _client(settings, FakeTranscription(), FakeEngine()) as client:
        resp = client.post("/api/demo/lectures", data={"model": "english", "language": "en"},
                           files={"audio": ("notes.txt", b"hello", "text/plain")})
        assert resp.status_code == 415 and resp.json()["code"] == "unsupported_media_type"


def test_generate_rules(settings: Settings) -> None:
    t, e = FakeTranscription(), FakeEngine()
    with _client(settings, t, e) as client:
        lecture = _upload(client).json()
        early = client.post(f"/api/demo/lectures/{lecture['id']}/generate",
                            json={"grade": 7, "subject": "science", "output_language": "en", "formats": ["notes"]})
        assert early.status_code in (409,)
        _wait(client, lecture["id"], "transcribed")
        video_hi = client.post(f"/api/demo/lectures/{lecture['id']}/generate",
                               json={"grade": 7, "subject": "science", "output_language": "hi",
                                     "formats": ["animation"]})
        assert video_hi.status_code == 400
        unknown = client.post(f"/api/demo/lectures/{lecture['id']}/generate",
                              json={"grade": 7, "subject": "science", "output_language": "en",
                                    "formats": ["notes"], "extra": 1})
        assert unknown.status_code == 400
        assert e.created == []


def test_transcription_submit_error_marks_failed(settings: Settings) -> None:
    with _client(settings, FakeTranscription(submit_status=404), FakeEngine()) as client:
        lecture = _upload(client).json()
        view = _wait(client, lecture["id"], "failed")
        assert view["error"]["code"] == "not_found"
