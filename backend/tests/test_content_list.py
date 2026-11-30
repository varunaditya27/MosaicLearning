from tests.conftest import wait_for_job
from tests.test_review import demo  # noqa: F401  (the fixture)
from tests.test_revisions import pending, reject  # noqa: F401  (the fixture)
from tests.test_submissions import teacher  # noqa: F401  (the fixture pending uses)


def test_the_owner_lists_their_materials_newest_first_with_filters(demo):
    teacher, student = demo
    items = teacher.get("/api/v1/content").json()["items"]
    assert len(items) == 3 and items == sorted(items, key=lambda c: c["id"], reverse=True)
    assert [c["format"] for c in teacher.get("/api/v1/content", params={"format": "quiz"}).json()["items"]] == ["quiz"]
    assert student.get("/api/v1/content").json()["items"] == []  # only one's own materials
    assert teacher.get("/api/v1/content", params={"format": "poem"}).status_code == 400


def test_versions_show_the_feedback_behind_a_revision(pending):
    teacher, review = pending
    wait_for_job(teacher, reject(teacher, review).json()["id"])
    content_id = teacher.get(f"/api/v1/teacher/reviews/{review['id']}").json()["review"]["content_id"]
    versions = teacher.get(f"/api/v1/content/{content_id}/versions").json()["items"]
    assert [v["version_number"] for v in versions] == [2, 1]
    assert versions[0]["source"] == "revised" and versions[0]["revision_feedback"]
    assert "revision_feedback" not in versions[1]
