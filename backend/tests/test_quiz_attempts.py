import pytest

from tests.conftest import make_client, register
from tests.test_review import demo  # noqa: F401  (the fixture)

RIGHT_MCQ = {"question_index": 0, "pick": 0}
WRONG_TRUE_FALSE = {"question_index": 1, "pick": 1}  # the seeded answer is False, which is pick 0
TYPED = {"question_index": 2, "typed": "Carbon dioxide"}


@pytest.fixture
def quiz(demo):
    teacher, student = demo
    content_id = next(r["content_id"] for r in teacher.get("/api/v1/teacher/reviews", params={"status": "approved"}).json()["items"]
                      if r["format"] == "quiz")
    return teacher, student, content_id


def attempts_url(content_id):
    return f"/api/v1/content/{content_id}/quiz-attempts"


def test_the_server_scores_an_attempt_and_every_try_is_kept(quiz):
    _, student, content_id = quiz
    first = student.post(attempts_url(content_id), json={"answers": [RIGHT_MCQ, WRONG_TRUE_FALSE, TYPED]})
    assert first.status_code == 201
    body = first.json()
    assert (body["score"], body["total"]) == (1, 2)  # the typed answer is saved but not scored
    assert [a["correct"] for a in body["answers"]] == [True, False, None]
    assert body["answers"][2]["typed"] == "Carbon dioxide"

    second = student.post(attempts_url(content_id), json={"answers": [RIGHT_MCQ, {"question_index": 1, "pick": 0}]}).json()
    assert (second["score"], second["total"]) == (2, 2)

    mine = student.get(attempts_url(content_id)).json()["items"]
    assert [a["id"] for a in mine] == [second["id"], body["id"]]  # newest first


@pytest.mark.parametrize("answers", [
    [{"question_index": 0, "pick": 9}],                              # no such option
    [{"question_index": 5, "pick": 0}],                              # no such question
    [RIGHT_MCQ, RIGHT_MCQ],                                          # the same question twice
    [{"question_index": 0, "pick": 0, "typed": "words"}],            # typed text on a multiple-choice question
    [{"question_index": 0}],                                         # nothing chosen
    [{"question_index": 2, "pick": 1}],                              # a pick on a typed question
    [{"question_index": 2, "typed": "x" * 1001}],                    # too long
    [],
])
def test_an_attempt_that_does_not_fit_the_quiz_is_refused(quiz, answers):
    _, student, content_id = quiz
    refused = student.post(attempts_url(content_id), json={"answers": answers})
    assert refused.status_code == 400 and refused.json()["code"] == "validation_failed"


def test_only_a_student_the_quiz_was_shared_with_can_answer_it(quiz, client):
    teacher, student, content_id = quiz
    assert teacher.post(attempts_url(content_id), json={"answers": [RIGHT_MCQ]}).status_code == 403
    outsider = make_client(client)
    register(outsider, "student", "outsider@example.com")
    assert outsider.post(attempts_url(content_id), json={"answers": [RIGHT_MCQ]}).status_code == 404
    slides = next(r["content_id"] for r in teacher.get("/api/v1/teacher/reviews", params={"status": "pending"}).json()["items"]
                  if r["format"] == "slides")
    assert student.post(attempts_url(slides), json={"answers": [RIGHT_MCQ]}).status_code == 404


def test_a_student_sees_only_their_own_tries(quiz, client):
    _, student, content_id = quiz
    student.post(attempts_url(content_id), json={"answers": [RIGHT_MCQ]})
    other = make_client(client)
    register(other, "student", "other@example.com")
    assert other.get(attempts_url(content_id)).json()["items"] == []


def test_the_owner_sees_named_attempts_from_their_classes_and_nobody_else_does(quiz, client):
    teacher, student, content_id = quiz
    student.post(attempts_url(content_id), json={"answers": [RIGHT_MCQ, WRONG_TRUE_FALSE, TYPED]})
    url = f"/api/v1/teacher/materials/{content_id}/quiz-attempts"
    items = teacher.get(url).json()["items"]
    assert len(items) == 1
    assert items[0]["student"]["display_name"] == "Asha" and items[0]["answers"][2]["typed"] == "Carbon dioxide"
    assert (items[0]["score"], items[0]["total"]) == (1, 2)

    assert student.get(url).status_code == 403
    rival = make_client(client)
    register(rival, "teacher", "rival@example.com")
    assert rival.get(url).status_code == 404
