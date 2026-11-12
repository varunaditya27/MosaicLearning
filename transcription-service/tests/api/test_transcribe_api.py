"""Contract conformance for every endpoint and error case in transcription.yaml."""

from __future__ import annotations

import json
import threading

import pytest

from app.schemas import SubmitRequest
from tests.conftest import (
    FIXTURES,
    LECTURE_ID,
    FakeDiarizer,
    FakeEngine,
    SlowLoader,
    assert_valid,
    contract_path,
    submit_body,
    wait_for,
)

PROBLEM = "application/problem+json"


def assert_problem(resp, status: int, code: str) -> dict:
    assert resp.status_code == status, resp.text
    assert resp.headers["content-type"].startswith(PROBLEM)
    body = resp.json()
    assert body["code"] == code
    assert_valid("error", body)
    return body


# --- fixtures themselves ---------------------------------------------------------------------------
def test_fixtures_match_contract_and_models():
    load = lambda n: json.loads((FIXTURES / n).read_text())  # noqa: E731
    SubmitRequest(**load("submit.request.json"))
    assert_valid("SubmitRequest", load("submit.request.json"))
    assert_valid("JobAccepted", load("submit.response.json"))
    for n in ("status.completed.json", "status.failed.json", "status.processing.json"):
        assert_valid("JobStatus", load(n))
    assert_valid("transcript", load("result.json"))
    for n in ("error.conflict.json", "error.not-found.json", "error.upstream-unavailable.json", "error.validation-failed.json"):
        assert_valid("error", load(n))


# --- happy path ----------------------------------------------------------------------------------
def test_health(client):
    r = client.get("/api/v1/health")
    assert r.status_code == 200 and r.json() == {"status": "ok"}


def test_submit_poll_result(client):
    r = client.post("/api/v1/transcribe", json=submit_body())
    assert r.status_code == 202
    accepted = r.json()
    assert_valid("JobAccepted", accepted)
    assert accepted["job_id"].startswith("transcribe_job_")

    status = wait_for(client, accepted["job_id"])
    assert_valid("JobStatus", status)
    assert status == {"job_id": accepted["job_id"], "lecture_id": LECTURE_ID, "status": "completed", "progress": 100}

    result = client.get(f"/api/v1/transcribe/{accepted['job_id']}/result").json()
    assert_valid("transcript", result)
    segs = result["transcription"]["segments"]
    # The single ASR segment is split at the speaker change; most speaking time = teacher.
    assert [(s["text"], s["speaker"]) for s in segs] == [("Plants make food.", "teacher"), ("Why green?", "student")]
    assert [s["id"] for s in segs] == [1, 2]
    assert result["transcription"]["full_text"] == "Plants make food. Why green?"
    md = result["metadata"]
    assert md["speakers_detected"] == 2
    assert md["engine"] == "faster-whisper" and md["model_used"] == "english" and md["language"] == "en"
    assert md["quality_flag"] == "good" and md["duration_seconds"] == 8.0


def test_speaker_detection_off_omits_speaker(client):
    r = client.post("/api/v1/transcribe", json=submit_body(speaker_detection=False))
    job_id = r.json()["job_id"]
    wait_for(client, job_id)
    result = client.get(f"/api/v1/transcribe/{job_id}/result").json()
    assert_valid("transcript", result)
    assert all("speaker" not in s for s in result["transcription"]["segments"])
    assert "speakers_detected" not in result["metadata"]


# --- 400 -----------------------------------------------------------------------------------------
@pytest.mark.parametrize(
    "overrides, pointer",
    [
        ({"surprise": 1}, "/surprise"),
        ({"model": "english", "language": "hi"}, "/language"),
        ({"model": "indic", "language": "en"}, "/language"),
        ({"model": "english", "engine": "indic-whisper"}, "/engine"),
        ({"model": "klingon"}, "/model"),
        ({"audio_path": "/tmp/x.wav"}, "/audio_path"),
        ({"audio_path": "/storage/lectures/x/lec.exe"}, "/audio_path"),
        ({"audio_path": "/storage/lectures/../secret.wav"}, "/audio_path"),
        ({"lecture_id": ""}, "/lecture_id"),
    ],
)
def test_validation_is_400(client, overrides, pointer):
    body = assert_problem(client.post("/api/v1/transcribe", json=submit_body(**overrides)), 400, "validation_failed")
    assert pointer in [e["field"] for e in body["errors"]]


def test_missing_required_field_is_400(client):
    body = submit_body()
    del body["model"]
    assert_problem(client.post("/api/v1/transcribe", json=body), 400, "validation_failed")


# --- 404 -----------------------------------------------------------------------------------------
def test_missing_audio_is_404(client):
    assert_problem(client.post("/api/v1/transcribe", json=submit_body(audio_path=contract_path("lec_missing"))), 404, "not_found")


def test_unknown_job_is_404(client):
    for r in (
        client.get("/api/v1/transcribe/transcribe_job_nope"),
        client.get("/api/v1/transcribe/transcribe_job_nope/result"),
        client.delete("/api/v1/transcribe/transcribe_job_nope"),
    ):
        assert_problem(r, 404, "not_found")


# --- 409, cancel ---------------------------------------------------------------------------------
def test_conflict_result_not_ready_and_cancel(make_client):
    gate = threading.Event()
    client = make_client({"faster-whisper": lambda: FakeEngine(gate=gate), "pyannote": FakeDiarizer})
    job_id = client.post("/api/v1/transcribe", json=submit_body()).json()["job_id"]
    wait_for(client, job_id, statuses=("processing",))

    assert_problem(client.post("/api/v1/transcribe", json=submit_body()), 409, "conflict")
    assert_problem(client.get(f"/api/v1/transcribe/{job_id}/result"), 409, "conflict")
    status = client.get(f"/api/v1/transcribe/{job_id}").json()
    assert_valid("JobStatus", status)
    assert status["status"] == "processing" and 0 < status["progress"] < 100

    assert client.delete(f"/api/v1/transcribe/{job_id}").status_code == 204
    assert_problem(client.delete(f"/api/v1/transcribe/{job_id}"), 404, "not_found")
    # The lecture is free again, and the audio file is untouched.
    gate.set()
    job2 = client.post("/api/v1/transcribe", json=submit_body())
    assert job2.status_code == 202
    assert wait_for(client, job2.json()["job_id"])["status"] == "completed"


def test_delete_discards_finished_result(client):
    job_id = client.post("/api/v1/transcribe", json=submit_body()).json()["job_id"]
    wait_for(client, job_id)
    assert client.delete(f"/api/v1/transcribe/{job_id}").status_code == 204
    assert_problem(client.get(f"/api/v1/transcribe/{job_id}/result"), 404, "not_found")


# --- 503 -----------------------------------------------------------------------------------------
def test_models_loading_is_503(make_client):
    loader = SlowLoader()
    client = make_client({"faster-whisper": lambda: loader, "pyannote": FakeDiarizer}, preload=False)
    r = client.post("/api/v1/transcribe", json=submit_body())
    body = assert_problem(r, 503, "upstream_unavailable")
    assert body["retryable"] is True and body["retry_after_seconds"] >= 1
    assert r.headers["retry-after"] == str(body["retry_after_seconds"])
    loader.release.set()


def test_engine_not_built_is_503(client):
    r = client.post("/api/v1/transcribe", json=submit_body(model="indic", language="hi"))
    assert assert_problem(r, 503, "upstream_unavailable")["retryable"] is True


def test_queue_full_is_503(make_client):
    client = make_client(max_queue=0)
    assert_problem(client.post("/api/v1/transcribe", json=submit_body()), 503, "upstream_unavailable")


# --- failed job ----------------------------------------------------------------------------------
def test_undecodable_audio_fails_job(client, settings):
    bad = settings.storage_path / "lectures" / "usr_x" / "lec_bad.mp3"
    bad.parent.mkdir(parents=True, exist_ok=True)
    bad.write_bytes(b"this is not audio")
    r = client.post("/api/v1/transcribe", json=submit_body(lecture_id="lec_bad", audio_path="/storage/lectures/usr_x/lec_bad.mp3"))
    status = wait_for(client, r.json()["job_id"])
    assert_valid("JobStatus", status)
    assert status["status"] == "failed"
    assert status["error"]["code"] == "transcription_failed" and status["error"]["retryable"] is False
    assert bad.exists()  # never deleted


def test_too_long_audio_fails_job(make_client, settings):
    client = make_client(max_duration_seconds=1)
    status = wait_for(client, client.post("/api/v1/transcribe", json=submit_body()).json()["job_id"])
    assert status["status"] == "failed" and status["error"]["code"] == "transcription_failed"


# --- restart -------------------------------------------------------------------------------------
def test_restart_marks_active_jobs_failed_retryable(settings):
    from app.jobs.store import JobStore

    store = JobStore(settings.job_dir, 24)
    store.load()
    job = store.create(LECTURE_ID, submit_body())
    assert store.mark_processing(job)

    restarted = JobStore(settings.job_dir, 24)
    restarted.load()
    again = restarted.get(job.job_id)
    assert again.status == "failed" and again.error["retryable"] is True
    assert_valid("JobStatus", again.status_body())
    assert restarted.active_for(LECTURE_ID) is None


def test_results_expire_after_ttl(settings):
    from app.jobs.store import JobStore

    store = JobStore(settings.job_dir, 24)
    store.load()
    job = store.create(LECTURE_ID, submit_body())
    store.mark_processing(job)
    store.complete(job, {"x": 1})
    job.finished_at -= 24 * 3600 + 1
    assert store.get(job.job_id) is None
    assert not (settings.job_dir / f"{job.job_id}.json").exists()
