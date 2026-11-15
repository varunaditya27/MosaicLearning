import json
from pathlib import Path

import jsonschema
import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app import seed_demo
from app.config import Settings
from app.models import Class, ClassMember, Content, ContentVersion, Job, PublishedMaterial, QuizAttempt, Review, User
from app.security import hash_password
from tests.conftest import make_client

SCHEMA = json.loads((Path(__file__).parents[2] / "contracts/schemas/generated-content.json").read_text())
TABLES = (User, Class, ClassMember, Content, ContentVersion, Review, PublishedMaterial, QuizAttempt, Job)
PASSWORD = "mosaic123"


@pytest.fixture
def db(client, database_url):  # `client` empties the tables again afterwards
    engine = create_engine(database_url)
    with Session(engine) as session:
        yield session
    engine.dispose()


@pytest.fixture
def seeded(db):
    assert seed_demo.run(db) is True
    return db


def counts(db):
    return {t.__tablename__: db.scalar(select(func.count()).select_from(t)) for t in TABLES}


def login(app_client, email):
    c = make_client(app_client)
    assert c.post("/api/v1/auth/login", json={"email": email, "password": PASSWORD}).status_code == 200
    return c


def test_seeding_twice_changes_nothing(seeded):
    before = counts(seeded)
    assert seed_demo.run(seeded) is False
    assert counts(seeded) == before


def test_the_school_has_three_teachers_six_classes_and_thirty_students(seeded):
    roles = dict(seeded.execute(select(User.role, func.count()).group_by(User.role)).all())
    assert roles == {"teacher": 3, "student": 30}
    classes = seeded.scalars(select(Class)).all()
    assert len(classes) == 6 and len({c.join_code for c in classes}) == 6
    members = {c.id: seeded.scalar(select(func.count()).select_from(ClassMember).where(ClassMember.class_id == c.id)) for c in classes}
    assert min(members.values()) >= 4
    in_a_class = set(seeded.scalars(select(ClassMember.user_id)))
    students = set(seeded.scalars(select(User.id).where(User.role == "student")))
    assert len(students - in_a_class) == 1  # one student has not joined a class, so that empty screen can be seen
    assert len(seeded.scalars(select(ClassMember.user_id).group_by(ClassMember.user_id).having(func.count() > 1)).all()) >= 3


def test_every_seeded_material_fits_the_contract(seeded):
    versions = seeded.scalars(select(ContentVersion)).all()
    assert len(versions) > 40
    for v in versions:
        jsonschema.validate(v.material, {"$ref": "#/$defs/material", "$defs": SCHEMA["$defs"]})


def test_the_rows_point_at_each_other_correctly(seeded):
    for review in seeded.scalars(select(Review)):
        version = seeded.get(ContentVersion, review.version_id)
        assert version.content_id == review.content_id and review.teacher_id == seeded.get(Content, review.content_id).owner_id
    for content in seeded.scalars(select(Content)):
        newest = seeded.scalar(select(func.max(ContentVersion.version_number)).where(ContentVersion.content_id == content.id))
        assert content.latest_version_number == newest
    for pinned in seeded.scalars(select(PublishedMaterial)):
        version = seeded.get(ContentVersion, pinned.version_id)
        assert version.content_id == pinned.content_id and version.status == "approved"
        assert seeded.get(Class, pinned.class_id).owner_id == seeded.get(Content, pinned.content_id).owner_id
    for attempt in seeded.scalars(select(QuizAttempt)):
        assert seeded.get(ClassMember, (attempt.class_id, attempt.student_id)) is not None
        assert seeded.get(PublishedMaterial, (attempt.content_id, attempt.class_id)).version_id == attempt.version_id
        assert 0 <= attempt.score <= attempt.total


def test_every_state_a_teacher_can_meet_is_present(seeded):
    assert {r.status for r in seeded.scalars(select(Review))} == {"draft", "pending", "approved", "changes_requested"}
    assert seeded.scalar(select(func.count()).select_from(Review).where(Review.ai_review_passed.is_(False))) >= 2
    assert seeded.scalar(select(func.count()).select_from(ContentVersion).where(ContentVersion.source == "revised")) >= 1
    jobs = {j.status: j for j in seeded.scalars(select(Job))}
    assert set(jobs) == {"completed", "failed"} and jobs["failed"].error["retryable"] is True
    shared_to_two = seeded.execute(select(PublishedMaterial.content_id).group_by(PublishedMaterial.content_id).having(func.count() > 1)).all()
    assert shared_to_two
    unshared = seeded.scalar(select(func.count()).select_from(Review).where(
        Review.status == "approved", ~Review.content_id.in_(select(PublishedMaterial.content_id))))
    assert unshared >= 1
    assert seeded.scalar(select(func.count()).select_from(QuizAttempt)) >= 30
    typed = [a for attempt in seeded.scalars(select(QuizAttempt)) for a in attempt.answers if a["typed"]]
    assert typed and any(a["correct"] is False for attempt in seeded.scalars(select(QuizAttempt)) for a in attempt.answers)


def test_the_seed_works_through_the_real_api(seeded, client):
    for email, classes in (("teacher@mosaic.test", 2), ("iyer@mosaic.test", 2), ("das@mosaic.test", 2)):
        teacher = login(client, email)
        assert len(teacher.get("/api/v1/classes").json()["items"]) == classes
        assert teacher.get("/api/v1/teacher/reviews", params={"status": "pending"}).json()["items"]
    rao = login(client, "teacher@mosaic.test")
    assert any(r["format"] == "quiz" for r in rao.get("/api/v1/teacher/reviews", params={"status": "approved"}).json()["items"])
    assert rao.get("/api/v1/teacher/reviews", params={"status": "draft"}).json()["items"] == []  # drafts belong to Ms. Das

    student = login(client, "student@mosaic.test")
    cls = student.get("/api/v1/classes").json()["items"][0]
    assert student.get(f"/api/v1/classes/{cls['id']}/materials").json()["items"]
    assert login(client, "student29@mosaic.test").get("/api/v1/classes").json()["items"] == []

    quiz = next(r for r in rao.get("/api/v1/teacher/reviews", params={"status": "approved"}).json()["items"] if r["title"].startswith("Quiz: The water cycle"))
    tries = rao.get(f"/api/v1/teacher/materials/{quiz['content_id']}/quiz-attempts").json()["items"]
    assert tries and all(t["student"]["display_name"] for t in tries)


def test_reset_removes_only_the_demo_accounts_and_their_files(seeded, tmp_path):
    outsider = User(id="usr_outsider", email="real.person@example.com", password_hash=hash_password("x"), display_name="Real", role="teacher")
    seeded.add(outsider)
    seeded.commit()
    version_id = seeded.scalars(select(ContentVersion.id)).first()
    pdf = tmp_path / "slides" / f"{version_id}.pdf"
    pdf.parent.mkdir(parents=True)
    pdf.write_bytes(b"%PDF-1.7")

    seed_demo.reset(seeded, Settings(materials_dir=tmp_path))
    assert [u.email for u in seeded.scalars(select(User))] == ["real.person@example.com"]
    assert not pdf.exists()
    assert all(n == 0 for table, n in counts(seeded).items() if table != "users")
    assert seed_demo.run(seeded) is True
