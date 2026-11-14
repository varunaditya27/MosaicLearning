import pytest

from app.seed import NOTES, QUIZ, SLIDES, material
from tests.conftest import make_client, register

SOURCE = {"transcript_text": "An invented lecture about plants.", "grade": 7, "subject": "science", "output_language": "en"}
BODY = {"job_id": "done1", "source": SOURCE}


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
    assert {i["status"] for i in items} == {"pending"}
    assert [i["title"] for i in items] == [NOTES["title"], "Quiz: " + SLIDES["deck_title"], SLIDES["deck_title"]]
    slides = teacher.get(f"/api/v1/teacher/reviews/{items[2]['id']}").json()["version"]["material"]
    assert "pdf_url" not in slides["body"] and slides["body"]["deck_title"] == SLIDES["deck_title"]
    assert len(teacher.get("/api/v1/teacher/reviews", params={"status": "pending"}).json()["items"]) == 3


def test_the_same_job_cannot_be_submitted_twice(teacher):
    assert teacher.post("/api/v1/teacher/submissions", json=BODY).status_code == 201
    again = teacher.post("/api/v1/teacher/submissions", json=BODY)
    assert again.status_code == 409 and again.json()["code"] == "conflict"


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
    assert teacher.post("/api/v1/teacher/submissions", json={"job_id": "done1"}).status_code == 400
