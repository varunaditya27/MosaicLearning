import uuid

import pytest
from sqlalchemy import select

from app.models import Job, User
from app.seed import STUDENT_EMAIL

from tests.conftest import make_client, register, wait_for_job
from tests.test_job_stream import events
from tests.test_review import demo  # noqa: F401  (the fixture)


def key() -> dict:
    return {"Idempotency-Key": str(uuid.uuid4())}


@pytest.fixture
def chat(demo):
    """The seeded teacher and student, and a class chat the student started."""
    teacher, student = demo
    class_id = student.get("/api/v1/classes").json()["items"][0]["id"]
    conv = student.post("/api/v1/conversations", json={"grade": 7, "subject": "science", "class_id": class_id}).json()
    return teacher, student, class_id, conv


def ask(student, conv_id, text="How do plants make food?", headers=None):
    return student.post(f"/api/v1/conversations/{conv_id}/messages", json={"text": text, "output_language": "en"},
                        headers=headers or key())


def test_learning_context_is_per_student(client):
    register(client, "student")
    assert client.get("/api/v1/context").status_code == 404
    body = {"grade": 8, "subject": "science", "language": "kn"}
    assert client.put("/api/v1/context", json=body).json() == body
    assert client.get("/api/v1/context").json() == body
    assert client.put("/api/v1/context", json={**body, "language": "fr"}).status_code == 400
    teacher = make_client(client)
    register(teacher, "teacher")
    assert teacher.get("/api/v1/context").status_code == 403


def test_curriculum_is_passed_through_for_signed_in_users(client, ai):
    assert client.get("/api/v1/curriculum/subjects").status_code == 401
    register(client, "teacher")
    assert client.get("/api/v1/curriculum/subjects").json()["items"][0]["id"] == "science"
    sent = client.get("/api/v1/curriculum/search", params={"q": "पौधे", "grade": 7}).json()["query"]
    assert sent == {"q": "पौधे", "grade": "7", "limit": "10"}  # unset filters are not sent
    assert client.get("/api/v1/curriculum/concepts/ncert-cls7-science-photosynthesis").json()["concept"]["grade"] == 7
    assert client.get("/api/v1/curriculum/concepts/no-such-concept").status_code == 404
    assert client.get("/api/v1/curriculum/browse", params={"grade": 13, "subject": "science"}).status_code == 400
    ai.down = True
    r = client.get("/api/v1/curriculum/subjects")
    assert r.status_code == 503 and r.json()["retryable"] is True


def test_a_chat_defaults_to_class_when_started_in_a_class(chat, client):
    _, student, class_id, conv = chat
    assert conv["visibility"] == "class" and conv["class_id"] == class_id and conv["title"] == "New chat"
    assert student.post("/api/v1/conversations", json={"grade": 7, "subject": "science"}).json()["visibility"] == "private"
    bad = student.post("/api/v1/conversations", json={"grade": 7, "subject": "science", "visibility": "class"})
    assert bad.status_code == 400
    outsider = make_client(client)
    register(outsider, "student", "other@example.com")
    assert outsider.post("/api/v1/conversations", json={"grade": 7, "subject": "science", "class_id": class_id}).status_code == 404
    assert outsider.get(f"/api/v1/conversations/{conv['id']}").status_code == 404


def test_asking_stores_both_messages_and_sends_history(chat, ai):
    _, student, _, conv = chat
    first = ask(student, conv["id"])
    assert first.status_code == 202 and first.json()["type"] == "answer" and first.json()["conversation_id"] == conv["id"]
    assert wait_for_job(student, first.json()["id"])["status"] == "completed"
    result = student.get(f"/api/v1/jobs/{first.json()['id']}/result").json()
    assert result["kind"] == "message" and result["conversation_id"] == conv["id"]

    messages = student.get(f"/api/v1/conversations/{conv['id']}/messages").json()["items"]
    assert [m["role"] for m in messages] == ["user", "assistant"]
    assert messages[1]["id"] == result["message_id"] and messages[1]["material"]["format"] == "answer"
    now = student.get(f"/api/v1/conversations/{conv['id']}").json()
    assert (now["title"], now["message_count"]) == ("How do plants make food?", 2)

    wait_for_job(student, ask(student, conv["id"], "And where?").json()["id"])
    sent = ai.answer_requests[-1]
    assert sent["question"] == "And where?" and sent["grade"] == 7 and sent["output_language"] == "en"
    assert [m["role"] for m in sent["history"]] == ["user", "assistant"]
    assert sent["history"][1]["content"] == "Plants make food in their leaves."


def test_the_same_key_returns_the_same_job(chat):
    _, student, _, conv = chat
    headers = key()
    job = ask(student, conv["id"], headers=headers).json()
    wait_for_job(student, job["id"])
    assert ask(student, conv["id"], headers=headers).json()["id"] == job["id"]
    assert ask(student, conv["id"], "Something else", headers=headers).status_code == 409
    assert student.post(f"/api/v1/conversations/{conv['id']}/messages", json={"text": "x", "output_language": "en"}).status_code == 400


def test_an_ai_error_fails_the_job_with_its_code(chat, ai):
    _, student, _, conv = chat
    ai.stream_error = {"type": "about:blank", "title": "Upstream unavailable", "status": 503, "code": "upstream_unavailable", "retryable": True}
    job = wait_for_job(student, ask(student, conv["id"]).json()["id"])
    assert job["status"] == "failed" and job["error"]["code"] == "upstream_unavailable"
    assert len(student.get(f"/api/v1/conversations/{conv['id']}/messages").json()["items"]) == 1


def test_the_teacher_sees_class_chats_with_the_name_and_never_private_ones(chat):
    teacher, student, class_id, conv = chat
    wait_for_job(student, ask(student, conv["id"]).json()["id"])
    url = f"/api/v1/teacher/classes/{class_id}/conversations"
    items = teacher.get(url).json()["items"]
    assert [(c["id"], c["student_name"]) for c in items] == [(conv["id"], "Asha")]
    assert len(teacher.get(f"{url}/{conv['id']}/messages").json()["items"]) == 2

    assert student.patch(f"/api/v1/conversations/{conv['id']}", json={"visibility": "private"}).json()["visibility"] == "private"
    assert teacher.get(url).json()["items"] == []
    assert teacher.get(f"{url}/{conv['id']}/messages").status_code == 404
    assert student.get(url).status_code == 403


def test_deleting_a_chat_removes_it_for_everyone(chat):
    teacher, student, class_id, conv = chat
    assert student.delete(f"/api/v1/conversations/{conv['id']}").status_code == 204
    assert student.get(f"/api/v1/conversations/{conv['id']}").status_code == 404
    assert teacher.get(f"/api/v1/teacher/classes/{class_id}/conversations").json()["items"] == []


def test_jobs_are_listed_and_cancel_is_idempotent(chat):
    _, student, _, conv = chat
    job = wait_for_job(student, ask(student, conv["id"]).json()["id"])
    assert [j["id"] for j in student.get("/api/v1/jobs").json()["items"]] == [job["id"]]
    assert student.get("/api/v1/jobs", params={"status": "failed"}).json()["items"] == []
    assert student.post(f"/api/v1/jobs/{job['id']}/cancel").json()["status"] == "completed"


def test_a_cancelled_job_streams_cancelled(chat):
    _, student, _, conv = chat
    with student.app.state.sessions() as db:  # a job caught mid-run
        db.add(Job(id="job_RUNNING1", owner_id=_owner(db), conversation_id=conv["id"],
                   type="answer", status="running", stage="content", idempotency_key=str(uuid.uuid4()), fingerprint="x"))
        db.commit()
    assert student.post("/api/v1/jobs/job_RUNNING1/cancel").json()["status"] == "cancelled"
    assert [name for name, _ in events(student, "job_RUNNING1")] == ["snapshot", "cancelled"]


def _owner(db):
    return db.scalar(select(User.id).where(User.email == STUDENT_EMAIL))


def test_textbook_chapters_are_passed_through_for_signed_in_users(client, ai):
    assert client.get("/api/v1/curriculum/sources/ncert-cls7-science-ch10").status_code == 401
    register(client, "student")
    assert client.get("/api/v1/curriculum/sources/ncert-cls7-science-ch10").json()["first_page"] == 141
    pdf = client.get("/api/v1/curriculum/sources/ncert-cls7-science-ch10/pdf")
    assert pdf.status_code == 200 and pdf.headers["content-type"] == "application/pdf" and pdf.content.startswith(b"%PDF")
    assert client.get("/api/v1/curriculum/sources/ncert-cls7-science-ch99/pdf").status_code == 404
