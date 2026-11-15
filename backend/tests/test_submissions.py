import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from app.seed import NOTES, QUIZ, SLIDES, material
from tests.conftest import SOURCE, make_client, register

BODY = {"job_id": "done1"}


@pytest.fixture
def teacher(client, engine):
    register(client, "teacher")
    slides = material("slides", {**SLIDES, "pdf_url": "/api/v1/jobs/done1/files/slides.pdf"})
    video = {"format": "animation", "output_language": "en", "grounded": False, "concept_ids": [], "citations": [],
             "review": material("notes", NOTES)["review"], "body": {"title": "v", "scenes": [], "video_url": "/x", "poster_url": "/y", "duration_seconds": 1}}
    engine.add_job("done1", [material("notes", NOTES), material("quiz", QUIZ), slides, video])
    return client


def test_submitting_a_finished_job_queues_its_text_materials_for_review(teacher):
    done = teacher.post("/api/v1/teacher/submissions", json=BODY)
    assert done.status_code == 201
    items = done.json()["items"]
    assert [i["format"] for i in items] == ["notes", "quiz", "slides"]  # the video is skipped
    assert {i["status"] for i in items} == {"draft"}
    assert [i["title"] for i in items] == [NOTES["title"], "Quiz: " + SLIDES["deck_title"], SLIDES["deck_title"]]
    slides = teacher.get(f"/api/v1/teacher/reviews/{items[2]['id']}").json()["version"]["material"]
    assert "pdf_url" not in slides["body"] and slides["body"]["deck_title"] == SLIDES["deck_title"]
    assert teacher.get("/api/v1/teacher/reviews").json()["items"] == []  # drafts are not in the queue
    sent = teacher.post("/api/v1/teacher/submissions/done1/send")
    assert sent.status_code == 200 and {i["status"] for i in sent.json()["items"]} == {"pending"}
    assert len(teacher.get("/api/v1/teacher/reviews", params={"status": "pending"}).json()["items"]) == 3


def test_submitting_the_same_job_again_returns_what_was_saved(teacher):
    first = teacher.post("/api/v1/teacher/submissions", json=BODY)
    again = teacher.post("/api/v1/teacher/submissions", json=BODY)
    assert first.status_code == 201 and again.status_code == 200
    assert [i["id"] for i in again.json()["items"]] == [i["id"] for i in first.json()["items"]]
    assert len(teacher.get("/api/v1/teacher/reviews", params={"status": "draft"}).json()["items"]) == 3


def test_sending_is_repeatable_and_only_the_owner_can_do_it(client, teacher):
    teacher.post("/api/v1/teacher/submissions", json=BODY)
    assert teacher.post("/api/v1/teacher/submissions/done1/send").status_code == 200
    assert {i["status"] for i in teacher.post("/api/v1/teacher/submissions/done1/send").json()["items"]} == {"pending"}
    assert teacher.post("/api/v1/teacher/submissions/nope/send").status_code == 404
    other = make_client(client)
    register(other, "teacher", "other@example.com")
    assert other.post("/api/v1/teacher/submissions/done1/send").status_code == 404
    assert other.delete("/api/v1/teacher/submissions/done1").status_code == 404


def test_discarding_removes_the_drafts_but_never_material_already_sent(teacher):
    items = teacher.post("/api/v1/teacher/submissions", json=BODY).json()["items"]
    assert teacher.delete("/api/v1/teacher/submissions/done1").status_code == 204
    assert teacher.get(f"/api/v1/teacher/reviews/{items[0]['id']}").status_code == 404
    assert teacher.get(f"/api/v1/content/{items[0]['content_id']}").status_code == 404
    assert teacher.delete("/api/v1/teacher/submissions/done1").status_code == 404

    teacher.post("/api/v1/teacher/submissions", json=BODY)
    teacher.post("/api/v1/teacher/submissions/done1/send")
    refused = teacher.delete("/api/v1/teacher/submissions/done1")
    assert refused.status_code == 409 and refused.json()["code"] == "conflict"


def test_unfinished_unknown_and_unreachable_jobs_are_refused(teacher, engine):
    engine.add_job("busy", [], status="running")
    assert teacher.post("/api/v1/teacher/submissions", json={**BODY, "job_id": "busy"}).status_code == 409
    assert teacher.post("/api/v1/teacher/submissions", json={**BODY, "job_id": "nope"}).status_code == 404
    engine.down = True
    down = teacher.post("/api/v1/teacher/submissions", json=BODY)
    assert down.status_code == 503 and down.json()["code"] == "upstream_unavailable" and down.json()["retryable"] is True


def test_only_teachers_submit_and_the_body_is_validated(client, teacher):
    student = make_client(client)
    register(student, "student")
    assert student.post("/api/v1/teacher/submissions", json=BODY).status_code == 403
    assert teacher.post("/api/v1/teacher/submissions", json={**BODY, "job_id": "../etc"}).status_code == 400
    assert teacher.post("/api/v1/teacher/submissions", json={}).status_code == 400


def test_the_source_comes_from_the_job_and_the_client_cannot_send_one(teacher, database_url):
    forged = teacher.post("/api/v1/teacher/submissions", json={"job_id": "done1", "source": {**SOURCE, "transcript_text": "forged"}})
    assert forged.status_code == 400
    assert teacher.post("/api/v1/teacher/submissions", json=BODY).status_code == 201
    db = create_engine(database_url)
    with db.connect() as conn:
        kept = conn.execute(text("SELECT DISTINCT source ->> 'transcript_text' FROM contents")).scalars().all()
    db.dispose()
    assert kept == [SOURCE["transcript_text"]]


def test_a_job_that_does_not_report_its_source_is_refused(teacher, engine):
    engine.add_job("old1", [], request=None)
    refused = teacher.post("/api/v1/teacher/submissions", json={"job_id": "old1"})
    assert refused.status_code == 409 and refused.json()["code"] == "conflict"


def test_the_database_refuses_a_second_content_item_for_the_same_job_and_format(teacher, database_url):
    teacher.post("/api/v1/teacher/submissions", json=BODY)
    db = create_engine(database_url)
    with db.begin() as conn, pytest.raises(IntegrityError):
        conn.execute(text("""INSERT INTO contents (id, owner_id, origin, format, title, source, latest_version_number, created_at)
                             SELECT 'cnt_dup', owner_id, origin, format, title, source, 1, now() FROM contents WHERE format = 'notes' LIMIT 1"""))
    db.dispose()
