from __future__ import annotations

import json
import time
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app import config

FIXTURES = Path(__file__).resolve().parents[3] / "contracts" / "fixtures" / "transcription"


OWNER = "usr_a"
HEADERS = {"x-mosaic-teacher": OWNER}


def fixture(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


@pytest.fixture
def lecture_app(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("EXPORT_DIR", str(tmp_path / "exports"))
    monkeypatch.setenv("LECTURE_DIR", str(tmp_path / "records"))
    monkeypatch.setenv("STORAGE_PATH", str(tmp_path / "storage"))
    config.get_settings.cache_clear()
    calls = []
    lecture_ids = []

    def upstream(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if request.method == "POST":
            lecture_ids.append(json.loads(request.content)["lecture_id"])
            return httpx.Response(202, json={**fixture("submit.response.json"), "lecture_id": lecture_ids[-1]})
        if request.method == "DELETE":
            return httpx.Response(204)
        if request.url.path.endswith("/result"):
            return httpx.Response(200, json={**fixture("result.json"), "lecture_id": lecture_ids[-1]})
        return httpx.Response(200, json={**fixture("status.completed.json"), "lecture_id": lecture_ids[-1]})

    from app.main import create_app
    yield lambda: TestClient(create_app(httpx.MockTransport(upstream)), headers=HEADERS), calls, tmp_path
    config.get_settings.cache_clear()


def wait(client: TestClient, lecture_id: str) -> dict:
    end = time.monotonic() + 5
    while time.monotonic() < end:
        item = client.get(f"/api/v1/lectures/{lecture_id}").json()
        if item["status"] != "transcribing":
            return item
        time.sleep(0.02)
    raise AssertionError("Transcription did not finish")


def test_upload_review_generate_restart_and_delete(lecture_app):
    make_client, calls, root = lecture_app
    with make_client() as client:
        response = client.post("/api/v1/lectures", data={"language": "en", "title": "Fictional lecture", "speaker_detection": "true"},
                               files={"audio": ("clip.wav", b"fictional-audio", "audio/wav")})
        assert response.status_code == 202
        lecture_id = response.json()["id"]
        assert wait(client, lecture_id)["status"] == "transcribed"
        assert (root / "storage" / "lectures" / "local" / f"{lecture_id}.wav").read_bytes() == b"fictional-audio"
        submit = next(r for r in calls if r.method == "POST")
        assert json.loads(submit.content) == {"lecture_id": lecture_id,
            "audio_path": f"/storage/lectures/local/{lecture_id}.wav", "model": "english",
            "language": "en", "speaker_detection": True}
        assert not client.app.state.manager.jobs
        changed = client.put(f"/api/v1/lectures/{lecture_id}/transcript", json={"text": "Edited fictional lecture."})
        assert changed.status_code == 200
        assert changed.json()["original"] == {**fixture("result.json"), "lecture_id": lecture_id}
        assert changed.json()["effective_text"] == "Edited fictional lecture."
        response = client.post(f"/api/v1/lectures/{lecture_id}/generate", json={
            "transcript_text": "ignored", "grade": 6, "subject": "science", "output_language": "en",
            "formats": ["notes"]})
        assert response.status_code == 202
        job_id = response.json()["job_id"]
        job = client.app.state.manager.get(job_id, OWNER)
        assert job.request.transcript_text == "Edited fictional lecture."
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if client.app.state.lectures.store.get(lecture_id, OWNER).get("saved_job"):
                break
            time.sleep(0.02)
        assert client.app.state.lectures.store.get(lecture_id, OWNER)["saved_job"]["status"] == "completed"

    with make_client() as client:
        assert client.get("/api/v1/lectures").json()["items"][0]["id"] == lecture_id
        assert client.get(f"/api/v1/lectures/{lecture_id}/transcript").json()["effective_text"] == "Edited fictional lecture."
        restored = client.get(f"/api/v1/jobs/{job_id}")
        assert restored.status_code == 200
        assert restored.json()["result"]["materials"][0]["format"] == "notes"
        assert client.delete(f"/api/v1/lectures/{lecture_id}").status_code == 204
        assert client.get(f"/api/v1/lectures/{lecture_id}").status_code == 404
        assert not (root / "storage" / "lectures" / "local" / f"{lecture_id}.wav").exists()


def test_upload_validation(lecture_app, monkeypatch):
    from app.lectures import routes

    make_client, _, root = lecture_app
    with make_client() as client:
        assert client.post("/api/v1/lectures", data={"language": "en"},
                           files={"audio": ("bad.txt", b"x", "text/plain")}).status_code == 415
        assert client.post("/api/v1/lectures", data={"language": "en"},
                           files={"audio": ("empty.wav", b"", "audio/wav")}).status_code == 400
        assert client.post("/api/v1/lectures", data={"language": "fr"},
                           files={"audio": ("clip.wav", b"x", "audio/wav")}).status_code == 400
        assert client.post("/api/v1/lectures", data={"language": "en", "engine": "indic-conformer"},
                           files={"audio": ("clip.wav", b"x", "audio/wav")}).status_code == 400
        monkeypatch.setattr(routes, "MAX_AUDIO_BYTES", 4)
        assert client.post("/api/v1/lectures", data={"language": "en"},
                           files={"audio": ("big.wav", b"12345", "audio/wav")}).status_code == 413
        assert not list((root / "storage" / "lectures" / "local").iterdir())


def test_generated_files_survive_restart_and_can_be_deleted(lecture_app, monkeypatch):
    from app.jobs import pipeline

    def render(_body, _grade, _subject, path, _language="en"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"%PDF-test")

    monkeypatch.setattr(pipeline, "render_slides_pdf", render)
    make_client, _, _ = lecture_app
    with make_client() as client:
        lecture_id = client.post("/api/v1/lectures", data={"language": "en"},
                                 files={"audio": ("clip.wav", b"fictional-audio", "audio/wav")}).json()["id"]
        wait(client, lecture_id)
        response = client.post(f"/api/v1/lectures/{lecture_id}/generate", json={
            "transcript_text": "ignored", "grade": 6, "subject": "science", "output_language": "en",
            "formats": ["slides"]})
        job_id = response.json()["job_id"]
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if client.app.state.lectures.store.get(lecture_id, OWNER).get("saved_job"):
                break
            time.sleep(0.02)
        assert client.app.state.lectures.store.get(lecture_id, OWNER).get("saved_job") is not None
    with make_client() as client:
        saved = client.get(f"/api/v1/jobs/{job_id}").json()
        pdf = saved["result"]["materials"][0]["body"]["pdf_url"]
        assert client.get(pdf).content == b"%PDF-test"
        assert client.delete(f"/api/v1/jobs/{job_id}").status_code == 204
        assert client.get(pdf).status_code == 404
        assert client.get(f"/api/v1/lectures/{lecture_id}/transcript").status_code == 200


def test_lecture_videos_and_poster_survive_restart(lecture_app, monkeypatch):
    from app.jobs import pipeline
    from app.render.video.tts import Narrator
    from tests.api.test_api import fake_render

    monkeypatch.setattr(pipeline, "render_video", fake_render)
    monkeypatch.setattr(Narrator, "missing_files", lambda self: [])
    make_client, _, _ = lecture_app
    with make_client() as client:
        lecture_id = client.post("/api/v1/lectures", data={"language": "en"},
                                 files={"audio": ("clip.wav", b"fictional-audio", "audio/wav")}).json()["id"]
        wait(client, lecture_id)
        response = client.post(f"/api/v1/lectures/{lecture_id}/generate", json={
            "transcript_text": "ignored", "grade": 6, "subject": "science", "output_language": "en",
            "formats": ["animation", "narrated_video"]})
        job_id = response.json()["job_id"]
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if client.app.state.lectures.store.get(lecture_id, OWNER).get("saved_job"):
                break
            time.sleep(0.02)
        assert client.app.state.lectures.store.get(lecture_id, OWNER).get("saved_job") is not None
    with make_client() as client:
        materials = client.get(f"/api/v1/jobs/{job_id}").json()["result"]["materials"]
        assert client.get(materials[0]["body"]["video_url"]).content == b"x"
        assert client.get(materials[1]["body"]["video_url"]).content == b"y"
        assert client.get(materials[1]["body"]["poster_url"]).content == b"p"


def test_storage_failure_does_not_log_audio_path(lecture_app, monkeypatch, caplog):
    make_client, _, root = lecture_app
    client = make_client()
    client._transport.raise_server_exceptions = False
    with client:
        def fail(_record):
            raise OSError("/sensitive/example-audio-path.wav")

        monkeypatch.setattr(client.app.state.lectures.store, "save", fail)
        response = client.post("/api/v1/lectures", data={"language": "en"},
                               files={"audio": ("clip.wav", b"fictional-audio", "audio/wav")})
        assert response.status_code == 500
        assert "/sensitive/example-audio-path.wav" not in caplog.text
        assert not list((root / "storage" / "lectures" / "local").iterdir())


def test_pending_transcription_resumes_after_content_engine_restart(lecture_app):
    from app.main import create_app

    polls = 0
    uploads = []
    lecture_id = None

    def upstream(request: httpx.Request) -> httpx.Response:
        nonlocal polls, lecture_id
        if request.method == "POST":
            lecture_id = json.loads(request.content)["lecture_id"]
            uploads.append(lecture_id)
            return httpx.Response(202, json={**fixture("submit.response.json"), "lecture_id": lecture_id})
        if request.url.path.endswith("/result"):
            return httpx.Response(200, json={**fixture("result.json"), "lecture_id": lecture_id})
        polls += 1
        status = fixture("status.processing.json" if polls == 1 else "status.completed.json")
        return httpx.Response(200, json={**status, "lecture_id": lecture_id})

    transport = httpx.MockTransport(upstream)
    with TestClient(create_app(transport), headers=HEADERS) as client:
        lecture = client.post("/api/v1/lectures", data={"language": "en"},
                              files={"audio": ("clip.wav", b"fictional-audio", "audio/wav")}).json()
        deadline = time.monotonic() + 5
        while polls < 1 and time.monotonic() < deadline:
            time.sleep(0.01)
        assert polls == 1
    with TestClient(create_app(transport), headers=HEADERS) as client:
        assert wait(client, lecture["id"])["status"] == "transcribed"
        assert uploads == [lecture["id"]]


def test_mismatched_transcription_result_is_rejected(lecture_app):
    from app.main import create_app

    _, _, root = lecture_app
    lecture_id = None

    def upstream(request: httpx.Request) -> httpx.Response:
        nonlocal lecture_id
        if request.method == "POST":
            lecture_id = json.loads(request.content)["lecture_id"]
            return httpx.Response(202, json={**fixture("submit.response.json"), "lecture_id": lecture_id})
        if request.url.path.endswith("/result"):
            return httpx.Response(200, json={**fixture("result.json"), "lecture_id": "lec_wrong"})
        return httpx.Response(200, json={**fixture("status.completed.json"), "lecture_id": lecture_id})

    with TestClient(create_app(httpx.MockTransport(upstream)), headers=HEADERS) as client:
        lecture = client.post("/api/v1/lectures", data={"language": "en"},
                              files={"audio": ("clip.wav", b"fictional-audio", "audio/wav")}).json()
        item = wait(client, lecture["id"])
        assert item["status"] == "failed" and item["error"]["code"] == "transcription_failed"
        assert (root / "storage" / "lectures" / "local" / f"{lecture['id']}.wav").exists()
        assert client.get(f"/api/v1/lectures/{lecture['id']}/transcript").status_code == 409
        assert client.put(f"/api/v1/lectures/{lecture['id']}/transcript", json={"text": "A fictional fallback."}).status_code == 200
