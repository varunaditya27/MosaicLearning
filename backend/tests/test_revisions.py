import uuid

import pytest
from sqlalchemy import create_engine, text

from tests.conftest import SOURCE, make_client, register, wait_for_job
from tests.test_submissions import BODY, teacher  # noqa: F401  (the fixture)


@pytest.fixture
def pending(teacher):
    teacher.post("/api/v1/teacher/submissions", json=BODY)
    items = teacher.post(f"/api/v1/teacher/submissions/{BODY['job_id']}/send").json()["items"]
    return teacher, next(i for i in items if i["format"] == "notes")


def reject(c, review, feedback="Add a section on water.", key=None):
    return c.post(f"/api/v1/teacher/reviews/{review['id']}/reject", json={"feedback": feedback},
                  headers={"Idempotency-Key": key or str(uuid.uuid4())})


def test_asking_for_changes_makes_a_new_version_and_a_new_pending_review(pending, ai):
    teacher, review = pending
    accepted = reject(teacher, review)
    assert accepted.status_code == 202 and accepted.json()["type"] == "revision"
    job = wait_for_job(teacher, accepted.json()["id"])
    assert job["status"] == "completed" and job["error"] is None

    kind, sent = ai.generate_requests[0]
    assert kind == "lecture-materials" and sent["formats"] == ["notes"] and sent["revision"]["feedback"] == "Add a section on water."
    assert sent["revision"]["previous_body"]["title"] == review["title"] and sent["transcript_text"] == SOURCE["transcript_text"]
    assert "concept_ids" in sent["revision"]  # the concepts of the version being revised keep the grounding

    result = teacher.get(f"/api/v1/jobs/{job['id']}/result").json()
    assert result["kind"] == "content" and result["items"][0]["content_id"] == review["content_id"]
    old = teacher.get(f"/api/v1/teacher/reviews/{review['id']}").json()["review"]
    assert old["status"] == "changes_requested" and old["feedback"] == "Add a section on water."
    new = next(r for r in teacher.get("/api/v1/teacher/reviews", params={"status": "pending"}).json()["items"]
               if r["content_id"] == review["content_id"])
    version = teacher.get(f"/api/v1/teacher/reviews/{new['id']}").json()["version"]
    assert version["version_number"] == 2 and version["source"] == "revised"
    assert version["revision_feedback"] == "Add a section on water." and version["status"] == "generated"
    assert teacher.get(f"/api/v1/content/{review['content_id']}").json()["version"]["version_number"] == 2


def test_the_same_idempotency_key_returns_the_same_job(pending, ai):
    teacher, review = pending
    key = str(uuid.uuid4())
    first = reject(teacher, review, key=key).json()
    wait_for_job(teacher, first["id"])
    assert reject(teacher, review, key=key).json()["id"] == first["id"]
    assert len(ai.generate_requests) == 1
    other = reject(teacher, review, feedback="Something else.", key=key)
    assert other.status_code == 409 and other.json()["code"] == "idempotency_conflict"


def test_an_idempotency_key_is_required_and_a_decided_review_cannot_be_rejected(pending):
    teacher, review = pending
    missing = teacher.post(f"/api/v1/teacher/reviews/{review['id']}/reject", json={"feedback": "x"})
    assert missing.status_code == 400 and missing.json()["code"] == "validation_failed"
    assert reject(teacher, review, feedback="").status_code == 400
    wait_for_job(teacher, reject(teacher, review).json()["id"])
    again = reject(teacher, review)
    assert again.status_code == 409 and again.json()["code"] == "conflict"


def test_a_failed_job_hands_the_review_back_so_the_teacher_can_ask_again(pending, ai):
    teacher, review = pending
    ai.generate_fails = True
    job = wait_for_job(teacher, reject(teacher, review).json()["id"])
    assert job["status"] == "failed" and job["error"]["code"] == "generation_failed" and job["error"]["retryable"] is True
    assert teacher.get(f"/api/v1/jobs/{job['id']}/result").status_code == 409
    assert teacher.get(f"/api/v1/teacher/reviews/{review['id']}").json()["review"]["status"] == "pending"
    ai.generate_fails = False
    assert wait_for_job(teacher, reject(teacher, review).json()["id"])["status"] == "completed"


def test_an_unreachable_ai_service_fails_the_job_as_retryable(pending, ai):
    teacher, review = pending
    ai.down = True
    job = wait_for_job(teacher, reject(teacher, review).json()["id"])
    assert job["status"] == "failed" and job["error"]["code"] == "upstream_unavailable" and job["error"]["retryable"] is True
    assert teacher.get(f"/api/v1/teacher/reviews/{review['id']}").json()["review"]["status"] == "pending"


def test_jobs_belong_to_their_owner(client, pending):
    teacher, review = pending
    job = reject(teacher, review).json()
    other = make_client(client)
    register(other, "teacher", "other@example.com")
    assert other.get(f"/api/v1/jobs/{job['id']}/status").status_code == 404
    assert other.get(f"/api/v1/jobs/{job['id']}/result").status_code == 404
    wait_for_job(teacher, job["id"])


def test_a_restart_fails_running_jobs_and_returns_their_reviews(pending, database_url):
    from sqlalchemy.orm import sessionmaker

    from app.services.revisions import recover
    teacher, review = pending
    db = create_engine(database_url)
    with db.begin() as conn:
        conn.execute(text("INSERT INTO jobs (id, owner_id, review_id, type, status, idempotency_key, fingerprint, created_at, updated_at) "
                          "SELECT 'job_lost', teacher_id, id, 'revision', 'running', 'k', 'f', now(), now() FROM reviews WHERE id = :r"),
                     {"r": review["id"]})
        conn.execute(text("UPDATE reviews SET status = 'changes_requested' WHERE id = :r"), {"r": review["id"]})
    recover(sessionmaker(db))
    job = teacher.get("/api/v1/jobs/job_lost/status").json()
    assert job["status"] == "failed" and job["error"]["retryable"] is True
    assert teacher.get(f"/api/v1/teacher/reviews/{review['id']}").json()["review"]["status"] == "pending"
    db.dispose()
