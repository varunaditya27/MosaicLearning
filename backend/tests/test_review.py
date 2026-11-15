import json
from pathlib import Path

import jsonschema
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.seed import JOIN_CODE, PASSWORD, SLIDES, STUDENT_EMAIL, TEACHER_EMAIL, material, seed
from tests.conftest import make_client, register

SCHEMA = json.loads((Path(__file__).parents[2] / "contracts/schemas/generated-content.json").read_text())


@pytest.fixture
def demo(client, database_url):
    engine = create_engine(database_url)
    with Session(engine) as db:
        assert seed(db)
    engine.dispose()
    student = make_client(client)
    for c, email in ((client, TEACHER_EMAIL), (student, STUDENT_EMAIL)):
        assert c.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD}).status_code == 200
    return client, student


def test_seeded_materials_match_the_contract_schema(demo):
    teacher, _ = demo
    for item in teacher.get("/api/v1/teacher/reviews").json()["items"]:
        material = teacher.get(f"/api/v1/teacher/reviews/{item['id']}").json()["version"]["material"]
        jsonschema.validate(material, {"$ref": "#/$defs/material", "$defs": SCHEMA["$defs"]})


def test_review_list_filters_by_status_and_shows_the_failed_ai_check(demo):
    teacher, _ = demo
    pending = teacher.get("/api/v1/teacher/reviews", params={"status": "pending"}).json()["items"]
    assert sorted(r["format"] for r in pending) == ["notes", "slides"]
    assert {r["format"]: r["ai_review_passed"] for r in pending} == {"notes": True, "slides": False}
    assert [r["format"] for r in teacher.get("/api/v1/teacher/reviews", params={"status": "approved"}).json()["items"]] == ["quiz"]


def test_approving_publishes_the_pinned_version_to_students(demo):
    teacher, student = demo
    cls = teacher.get("/api/v1/classes").json()["items"][0]
    assert cls["join_code"] == JOIN_CODE
    before = student.get(f"/api/v1/classes/{cls['id']}/materials").json()["items"]
    assert [m["format"] for m in before] == ["quiz"]

    review = next(r for r in teacher.get("/api/v1/teacher/reviews", params={"status": "pending"}).json()["items"] if r["format"] == "notes")
    assert student.get(f"/api/v1/content/{review['content_id']}").status_code == 404
    done = teacher.post(f"/api/v1/teacher/reviews/{review['id']}/approve", json={"class_ids": [cls["id"]]})
    assert done.status_code == 200
    assert done.json()["review"]["status"] == "approved" and done.json()["published_class_ids"] == [cls["id"]]
    assert teacher.post(f"/api/v1/teacher/reviews/{review['id']}/approve", json={"class_ids": [cls["id"]]}).status_code == 409

    assert {m["format"] for m in student.get(f"/api/v1/classes/{cls['id']}/materials").json()["items"]} == {"quiz", "notes"}
    got = student.get(f"/api/v1/content/{review['content_id']}")
    assert got.status_code == 200 and got.json()["version"]["id"] == review["version_id"]
    assert student.get(f"/api/v1/content/{review['content_id']}", params={"version_id": review["version_id"]}).status_code == 403


def test_unpublish_removes_student_access_and_other_teachers_cannot_see_reviews(demo, client):
    teacher, student = demo
    cls = teacher.get("/api/v1/classes").json()["items"][0]
    quiz = teacher.get("/api/v1/teacher/reviews", params={"status": "approved"}).json()["items"][0]
    assert student.get(f"/api/v1/content/{quiz['content_id']}").status_code == 200
    assert teacher.post(f"/api/v1/teacher/materials/{quiz['content_id']}/unpublish", json={"class_ids": [cls["id"]]}).status_code == 204
    assert student.get(f"/api/v1/content/{quiz['content_id']}").status_code == 404
    assert student.get("/api/v1/teacher/reviews").status_code == 403

    other = make_client(client)
    other.post("/api/v1/auth/register", json={"email": "other@example.com", "password": "mosaic123", "display_name": "O", "role": "teacher"})
    assert other.get(f"/api/v1/teacher/reviews/{quiz['id']}").status_code == 404
    assert other.post(f"/api/v1/teacher/reviews/{quiz['id']}/approve", json={"class_ids": [cls["id"]]}).status_code == 404


PDF_LINK = "/api/v1/jobs/ab12cd34/files/slides.pdf"


def submit_slides(teacher, engine, pdf: bytes | None):
    if pdf is not None:
        engine.files[PDF_LINK] = pdf
    engine.add_job("ab12cd34", [material("slides", {**SLIDES, "pdf_url": PDF_LINK})])
    teacher.post("/api/v1/teacher/submissions", json={"job_id": "ab12cd34"})
    return teacher.post("/api/v1/teacher/submissions/ab12cd34/send").json()["items"][0]


def test_a_decks_pdf_is_kept_and_only_those_who_may_see_the_deck_get_it(demo, engine):
    teacher, student = demo
    item = submit_slides(teacher, engine, b"%PDF-1.7 an invented deck")
    url = f"/api/v1/content/{item['content_id']}/pdf"
    body = teacher.get(f"/api/v1/teacher/reviews/{item['id']}").json()["version"]["material"]["body"]
    assert body["pdf_url"] == url
    jsonschema.validate(teacher.get(f"/api/v1/teacher/reviews/{item['id']}").json()["version"]["material"],
                        {"$ref": "#/$defs/material", "$defs": SCHEMA["$defs"]})

    own = teacher.get(url)
    assert own.status_code == 200 and own.content == b"%PDF-1.7 an invented deck" and own.headers["content-type"] == "application/pdf"
    assert student.get(url).status_code == 404  # not published yet

    cls = teacher.get("/api/v1/classes").json()["items"][0]
    assert teacher.post(f"/api/v1/teacher/reviews/{item['id']}/approve", json={"class_ids": [cls["id"]]}).status_code == 200
    assert student.get(url).content == b"%PDF-1.7 an invented deck"

    outsider = make_client(teacher)
    register(outsider, "student", "outsider@example.com")
    assert outsider.get(url).status_code == 404


@pytest.mark.parametrize("pdf", [None, b"this is not a pdf"])
def test_a_missing_or_bad_pdf_is_dropped_without_failing_the_submission(demo, engine, pdf):
    teacher, _ = demo
    item = submit_slides(teacher, engine, pdf)
    body = teacher.get(f"/api/v1/teacher/reviews/{item['id']}").json()["version"]["material"]["body"]
    assert "pdf_url" not in body
    assert teacher.get(f"/api/v1/content/{item['content_id']}/pdf").status_code == 404
