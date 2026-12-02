from __future__ import annotations

import asyncio
import copy
import json
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import config
from app.jobs import pipeline as job_pipeline
from app.generate.models import ScenePlan
from app.jobs import JobManager
from app.llm.mock import MockClient, _REPLIES
from app.render.video.tts import Narrator
from app.api.schemas import JobRequest
from tests.conftest import Scripted

OWNER = "usr_a"
HEADERS = {"x-mosaic-teacher": OWNER}
BODY = {"transcript_text": "A fictional lecture about water.", "grade": 6, "subject": "science",
        "output_language": "en", "formats": ["notes", "quiz"]}


async def fake_render(plan: ScenePlan, narrator, work: Path, settings, on_stage, plain_animation: bool = False, language: str = "en") -> dict:
    work.mkdir(parents=True, exist_ok=True)
    out = {"scenes": [{"heading": s.heading, "narration": s.narration} for s in plan.scenes],
           "duration_seconds": 1.0, "animation": work / "animation.mp4"}
    out["animation"].write_bytes(b"x")
    out["poster"] = work / "poster.jpg"
    out["poster"].write_bytes(b"p")
    if narrator:
        out["narrated_video"] = work / "narrated_video.mp4"
        out["narrated_video"].write_bytes(b"y")
    return out


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("EXPORT_DIR", str(tmp_path / "exports"))
    monkeypatch.setenv("MAX_TRANSCRIPT_CHARS", "500")
    config.get_settings.cache_clear()
    monkeypatch.setattr(job_pipeline, "render_video", fake_render)
    monkeypatch.setattr(Narrator, "missing_files", lambda self: [])
    from app.main import create_app
    with TestClient(create_app(), headers=HEADERS) as c:
        yield c
    config.get_settings.cache_clear()


def wait(client, job_id, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        view = client.get(f"/api/v1/jobs/{job_id}").json()
        if view["status"] in ("completed", "failed", "cancelled"):
            return view
        time.sleep(0.05)
    raise AssertionError("job did not finish")


def test_unreadable_model_files_count_as_missing_not_a_crash(monkeypatch, tmp_path):
    model = tmp_path / "m.onnx"
    model.write_bytes(b"x")
    narrator = Narrator(model, tmp_path / "v.bin", "af_heart", 1.0)
    assert narrator.missing_files() == [str(tmp_path / "v.bin")]

    def denied(self):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(Path, "is_file", denied)
    assert len(narrator.missing_files()) == 2


async def test_silent_narration_is_rejected(tmp_path):
    import numpy as np

    class FakeKokoro:
        def get_voices(self): return ["af_heart"]
        def create_timed(self, *a, **k): return np.zeros(24000, dtype=np.float32), 24000, []

    narrator = Narrator(tmp_path / "m", tmp_path / "v", "af_heart", 1.0)
    narrator._kokoro = FakeKokoro()
    with pytest.raises(Exception) as e:
        narrator._synthesize("hello there", tmp_path / "out.wav")
    assert getattr(e.value, "code", "") == "generation_failed"


def test_health(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200 and r.json()["llm_provider"] == "mock"
    assert r.json()["max_transcript_chars"] == 500 and r.json()["exports_writable"] is True


def test_slides_come_with_a_pdf_that_is_served_and_exported(client, tmp_path):
    jid = client.post("/api/v1/jobs", json={**BODY, "formats": ["slides"]}).json()["job_id"]
    view = wait(client, jid)
    body = view["result"]["materials"][0]["body"]
    assert body["pdf_url"] == f"/api/v1/jobs/{jid}/files/slides.pdf" and body["deck_title"]
    assert set(body["slides"][0]) == {"title", "bullets", "explanation", "example", "question", "answer", "layout", "visual"}
    pdf = client.get(body["pdf_url"])
    assert pdf.status_code == 200 and pdf.headers["content-type"] == "application/pdf" and pdf.content[:5] == b"%PDF-"
    exported = list((tmp_path / "exports").iterdir())
    assert len(exported) == 1 and (exported[0] / "slides.pdf").is_file()


def test_each_export_folder_is_numbered_per_class_and_subject(client, tmp_path):
    for body in (BODY, BODY, {**BODY, "grade": 7}, {**BODY, "subject": "maths"}, BODY):
        wait(client, client.post("/api/v1/jobs", json={**body, "formats": ["slides"]}).json()["job_id"])
    names = sorted(p.name for p in (tmp_path / "exports").iterdir())
    assert names == ["class-6-maths-1", "class-6-science-1", "class-6-science-2", "class-6-science-3", "class-7-science-1"]


def test_a_job_shows_the_source_it_was_made_from_but_not_a_revision(client):
    r = client.post("/api/v1/jobs", json=BODY)
    view = wait(client, r.json()["job_id"])
    assert view["request"] == {k: BODY[k] for k in ("transcript_text", "grade", "subject", "output_language")}


def test_happy_path_keeps_requested_order(client):
    r = client.post("/api/v1/jobs", json={**BODY, "formats": ["quiz", "slides", "notes", "explanation"]})
    assert r.status_code == 202 and r.headers["location"].endswith(r.json()["job_id"])
    view = wait(client, r.json()["job_id"])
    assert view["status"] == "completed"
    mats = view["result"]["materials"]
    assert [m["format"] for m in mats] == ["quiz", "slides", "notes", "explanation"]
    assert all(m["grounded"] is False and m["citations"] == [] and m["concept_ids"] == [] for m in mats)
    assert set(mats[0]["review"]) == {"passed", "scores", "issues", "attempts"}


def test_finished_videos_are_copied_to_the_export_folder(client, tmp_path):
    jid = client.post("/api/v1/jobs", json={**BODY, "formats": ["animation", "narrated_video"]}).json()["job_id"]
    wait(client, jid)
    folders = list((tmp_path / "exports").iterdir())
    assert [f.name for f in folders] == ["class-6-science-1"]
    assert sorted(p.name for p in folders[0].iterdir()) == ["animation.mp4", "narrated_video.mp4", "poster.jpg"]
    client.delete(f"/api/v1/jobs/{jid}")  # discarding a job must not remove the saved copy
    assert len(list(folders[0].iterdir())) == 3


async def test_an_unwritable_export_folder_does_not_fail_the_job(settings, tmp_path, monkeypatch):
    monkeypatch.setattr(job_pipeline, "render_video", fake_render)
    blocker = tmp_path / "blocker"
    blocker.write_text("a file where a folder is needed")
    mgr = JobManager(settings.model_copy(update={"export_dir": blocker / "exports"}), MockClient(),
                     Narrator(Path("x"), Path("y"), "a", 1.0))
    await mgr.start()
    job = mgr.submit(JobRequest(**{**BODY, "formats": ["animation"]}), OWNER)
    await job.task
    assert job.status == "completed"
    await mgr.stop()


def test_video_formats_and_file_download(client):
    r = client.post("/api/v1/jobs", json={**BODY, "formats": ["animation", "narrated_video"]})
    jid = r.json()["job_id"]
    view = wait(client, jid)
    assert view["status"] == "completed"
    urls = [m["body"]["video_url"] for m in view["result"]["materials"]]
    assert urls == [f"/api/v1/jobs/{jid}/files/animation.mp4", f"/api/v1/jobs/{jid}/files/narrated_video.mp4"]
    assert client.get(urls[1]).content == b"y"
    posters = {m["body"]["poster_url"] for m in view["result"]["materials"]}
    assert posters == {f"/api/v1/jobs/{jid}/files/poster.jpg"}
    poster = client.get(posters.pop())
    assert poster.content == b"p" and poster.headers["content-type"] == "image/jpeg"
    assert client.get(f"/api/v1/jobs/{jid}/files/..%2Fsecret").status_code == 404
    assert client.get(f"/api/v1/jobs/{jid}/files/other.mp4").status_code == 404


@pytest.mark.parametrize("patch,field", [
    ({"grade": 13}, "/grade"), ({"subject": "Bad Subject"}, "/subject"), ({"formats": []}, "/formats"),
    ({"formats": ["notes", "notes"]}, "/"), ({"transcript_text": "   "}, "/"), ({"extra": 1}, "/extra"),
    ({"formats": ["poem"]}, "/formats/0"),
])
def test_bad_requests_are_400_problem_json(client, patch, field):
    r = client.post("/api/v1/jobs", json={**BODY, **patch})
    assert r.status_code == 400 and r.headers["content-type"].startswith("application/problem+json")
    body = r.json()
    assert body["code"] == "validation_failed" and body["retryable"] is False
    assert field in [e["field"] for e in body["errors"]]
    assert "fictional lecture" not in r.text  # the transcript is never echoed back


def test_malformed_json_is_400(client):
    r = client.post("/api/v1/jobs", content=b"{nope", headers={"content-type": "application/json"})
    assert r.status_code == 400 and r.json()["code"] == "validation_failed"


def test_oversize_transcript_is_413(client):
    r = client.post("/api/v1/jobs", json={**BODY, "transcript_text": "x" * 501})
    assert r.status_code == 413 and r.json()["code"] == "payload_too_large"


def test_unknown_job_and_route_are_404_problems(client):
    for url in ("/api/v1/jobs/nope", "/api/v1/nothing"):
        r = client.get(url)
        assert r.status_code == 404 and r.json()["code"] == "not_found"


def test_delete_discards_a_finished_job(client):
    jid = client.post("/api/v1/jobs", json=BODY).json()["job_id"]
    wait(client, jid)
    assert client.delete(f"/api/v1/jobs/{jid}").status_code == 204
    assert client.get(f"/api/v1/jobs/{jid}").status_code == 404


async def test_cancel_before_the_task_starts(settings):
    mgr = JobManager(settings, Scripted(), Narrator(Path("x"), Path("y"), "af_heart", 1.0))
    await mgr.start()
    job = mgr.submit(JobRequest(**BODY), OWNER)
    mgr.cancel_or_discard(job.id)  # no await in between: the task has not run yet
    await asyncio.sleep(0.1)
    assert job.status == "cancelled" and job.error["code"] == "job_cancelled"
    await mgr.stop()


async def test_cancel_while_running_stops_llm_work(settings):
    class Hang(Scripted):
        async def _complete(self, *a):
            self.calls.append("x")
            await asyncio.sleep(60)

    llm = Hang()
    mgr = JobManager(settings, llm, Narrator(Path("x"), Path("y"), "af_heart", 1.0))
    await mgr.start()
    job = mgr.submit(JobRequest(**BODY), OWNER)
    await asyncio.sleep(0.1)
    assert job.status == "running"
    mgr.cancel_or_discard(job.id)
    await asyncio.sleep(0.1)
    assert job.status == "cancelled" and job.task.done()
    await mgr.stop()


async def test_llm_failure_becomes_a_failed_job_with_problem(settings):
    mgr = JobManager(settings, Scripted(["{}"] * 20, max_retries=1), Narrator(Path("x"), Path("y"), "a", 1.0))
    await mgr.start()
    job = mgr.submit(JobRequest(**{**BODY, "formats": ["notes"]}), OWNER)
    await job.task
    assert job.status == "failed" and job.error["code"] == "generation_failed" and job.error["retryable"]
    assert "transcript" not in str(job.error).lower()
    await mgr.stop()


async def test_unexpected_crash_is_internal_error_without_details(settings):
    class Boom(MockClient):
        async def _complete(self, *a):
            raise KeyError("secret transcript text")

    mgr = JobManager(settings, Boom(), Narrator(Path("x"), Path("y"), "a", 1.0))
    await mgr.start()
    job = mgr.submit(JobRequest(**{**BODY, "formats": ["notes"]}), OWNER)
    await job.task
    assert job.error["code"] in ("internal_error", "generation_failed")
    assert "secret transcript" not in str(job.error)
    await mgr.stop()


def test_a_revision_needs_exactly_one_text_format():
    from pydantic import ValidationError

    revision = {"previous_body": {"title": "t", "sections": []}, "feedback": "Shorter."}
    assert JobRequest(**{**BODY, "formats": ["notes"], "revision": revision}).revision.feedback == "Shorter."
    for formats in (["notes", "quiz"], ["animation"]):
        with pytest.raises(ValidationError):
            JobRequest(**{**BODY, "formats": formats, "revision": revision})
    with pytest.raises(ValidationError):
        JobRequest(**{**BODY, "formats": ["notes"], "revision": {**revision, "feedback": ""}})


def test_a_deck_written_elsewhere_renders_to_a_pdf(client):
    slide = {"title": "Leaves make food", "bullets": ["Sunlight", "Water"], "explanation": "Plants cook with light.",
             "example": "A leaf in the sun.", "question": "What do leaves need?", "answer": "Light and water."}
    r = client.post("/api/v1/render/slides-pdf", json={"body": {"deck_title": "Plants", "slides": [slide]}, "grade": 7,
                                                       "subject": "science", "language": "hi"})
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf" and r.content.startswith(b"%PDF")
    assert client.post("/api/v1/render/slides-pdf", json={"body": {"deck_title": "x", "slides": []}, "grade": 7,
                                                           "subject": "science"}).status_code == 400


def test_a_job_belongs_to_the_teacher_who_made_it(client):
    job_id = client.post("/api/v1/jobs", json=BODY).json()["job_id"]
    wait(client, job_id)
    other = {"x-mosaic-teacher": "usr_b"}
    for method, path in (("get", ""), ("get", "/stream"), ("get", "/files/slides.pdf"), ("delete", "")):
        r = getattr(client, method)(f"/api/v1/jobs/{job_id}{path}", headers=other)
        assert r.status_code == 404, path
    assert client.get(f"/api/v1/jobs/{job_id}").status_code == 200  # still there for its owner


def test_a_request_without_a_teacher_is_refused(client):
    r = client.get("/api/v1/jobs/abc", headers={"x-mosaic-teacher": ""})
    assert r.status_code == 401 and r.json()["code"] == "unauthenticated"
    assert client.get("/api/v1/lectures", headers={"x-mosaic-teacher": "bad value!"}).status_code == 401


def test_lectures_are_listed_only_for_their_owner_and_old_ones_stay_hidden(client):
    store = client.app.state.lectures.store
    store.records["lec_old"] = {"id": "lec_old", "title": "saved before owners existed"}
    store.records["lec_mine"] = {"id": "lec_mine", "owner": OWNER, "title": "mine", "status": "transcribed", "model": "english",
                                "language": "en", "created_at": "2026-01-01T00:00:00+00:00", "audio_name": "x"}
    assert [i["id"] for i in client.get("/api/v1/lectures").json()["items"]] == ["lec_mine"]
    assert client.get("/api/v1/lectures", headers={"x-mosaic-teacher": "usr_b"}).json()["items"] == []
    assert client.get("/api/v1/lectures/lec_old").status_code == 404
    assert client.get("/api/v1/lectures/lec_mine", headers={"x-mosaic-teacher": "usr_b"}).status_code == 404


def _manager(settings):
    return JobManager(settings, MockClient(), Narrator(Path("x"), Path("y"), "af_heart", 1.0))


async def test_a_finished_job_survives_a_restart_with_its_owner(settings):
    first = _manager(settings)
    await first.start()
    job = first.submit(JobRequest(**BODY), OWNER)
    await job.task
    await first.stop()
    second = _manager(settings)
    await second.start()
    again = second.get(job.id, OWNER)
    assert again.status == "completed" and again.view()["result"] == job.view()["result"]
    with pytest.raises(Exception) as other:
        second.get(job.id, "usr_b")
    assert other.value.status == 404
    await second.stop()


async def test_a_job_the_restart_interrupted_fails_as_retryable(settings):
    first = _manager(settings)
    await first.start()
    job = first.submit(JobRequest(**BODY), OWNER)
    job.task.cancel()
    await first.stop()
    record = job.record() | {"status": "running", "stage": "notes"}  # as if the process died mid-run
    (first.root / job.id / "job.json").write_text(json.dumps(record))
    second = _manager(settings)
    await second.start()
    view = second.get(job.id, OWNER).view()
    assert view["status"] == "failed" and view["error"]["retryable"] is True and view["error"]["code"] == "internal_error"
    await second.stop()


async def test_a_folder_without_a_readable_record_is_removed_on_start(settings):
    junk = settings.data_dir / "jobs" / "junk"
    junk.mkdir(parents=True)
    (junk / "job.json").write_text("not json")
    manager = _manager(settings)
    await manager.start()
    assert not junk.exists() and manager.jobs == {}
    await manager.stop()


def _speech_app(monkeypatch, tmp_path, reply):
    """An app wired to a stand-in speech service, and the narrators the pipeline was given."""
    import httpx
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    monkeypatch.setenv("EXPORT_DIR", str(tmp_path / "exports"))
    monkeypatch.setenv("SPEECH_SERVICE_URL", "http://speech.test")
    config.get_settings.cache_clear()
    seen: list = []

    async def recording_render(plan, narrator, *args, **kwargs):
        seen.append(narrator)
        return await fake_render(plan, narrator, *args, **kwargs)

    monkeypatch.setattr(job_pipeline, "render_video", recording_render)
    from app.main import create_app
    return TestClient(create_app(speech_transport=httpx.MockTransport(reply)), headers=HEADERS), seen


def test_a_narrated_video_in_an_indian_language_is_narrated_by_the_speech_service(monkeypatch, tmp_path):
    from app.render.video.tts import RemoteNarrator
    client, seen = _speech_app(monkeypatch, tmp_path, lambda r: __import__("httpx").Response(200, json={"status": "ok"}))
    with client:
        r = client.post("/api/v1/jobs", json={**BODY, "output_language": "kn", "formats": ["narrated_video"]})
        assert r.status_code == 202
        assert wait(client, r.json()["job_id"])["status"] == "completed"
        assert client.get("/api/v1/health").json()["speech_service"] is True
    assert len(seen) == 1 and isinstance(seen[0], RemoteNarrator) and seen[0].language == "kn"


def test_english_narration_stays_with_kokoro_even_when_the_speech_service_is_set(monkeypatch, tmp_path):
    from app.render.video.tts import Narrator
    monkeypatch.setattr(Narrator, "missing_files", lambda self: [])
    client, seen = _speech_app(monkeypatch, tmp_path, lambda r: __import__("httpx").Response(200, json={"status": "ok"}))
    with client:
        r = client.post("/api/v1/jobs", json={**BODY, "formats": ["narrated_video"]})
        assert wait(client, r.json()["job_id"])["status"] == "completed"
    assert isinstance(seen[0], Narrator)


def test_without_a_speech_service_an_indian_language_narration_is_refused_but_a_silent_video_is_not(client):
    r = client.post("/api/v1/jobs", json={**BODY, "output_language": "ta", "formats": ["narrated_video"]})
    assert r.status_code == 503 and r.json()["code"] == "upstream_unavailable"
    ok = client.post("/api/v1/jobs", json={**BODY, "output_language": "ta", "formats": ["animation"]})
    assert ok.status_code == 202
    assert client.get("/api/v1/health").json()["speech_service"] is False
