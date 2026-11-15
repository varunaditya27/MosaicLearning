from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.errors import ProblemError, validation_error
from app.ids import new_id
from app.models import Class, Content, ContentVersion, QuizAttempt, User
from app.schemas.quiz import QuizAttemptIn, QuizAttemptOut, StudentRef, TeacherQuizAttemptOut
from app.services.content import pinned_for
from app.services.pagination import paginate


def grade(questions: list[dict], body: QuizAttemptIn) -> tuple[list[dict], int, int]:
    """Check a try against the quiz and score it: (answers with `correct`, score, scored questions in the quiz)."""
    answers, seen = [], set()
    for position, given in enumerate(body.answers):
        where = f"/answers/{position}"
        if given.question_index >= len(questions):
            raise validation_error(f"{where}/question_index", "is not a question in this quiz")
        if given.question_index in seen:
            raise validation_error(f"{where}/question_index", "is answered twice")
        seen.add(given.question_index)
        question = questions[given.question_index]
        if question["type"] == "short_answer":
            typed = (given.typed or "").strip()
            if given.pick is not None or not typed:
                raise validation_error(where, "needs typed text and no pick")
            answers.append({"question_index": given.question_index, "pick": None, "typed": typed, "correct": None})
            continue
        mcq = question["type"] == "mcq"
        if given.typed is not None or given.pick is None or given.pick >= (len(question["options"]) if mcq else 2):
            raise validation_error(where, "needs a pick that is one of the options, and no typed text")
        right = question["answer_index"] if mcq else int(question["answer"])
        answers.append({"question_index": given.question_index, "pick": given.pick, "typed": None, "correct": given.pick == right})
    return answers, sum(1 for a in answers if a["correct"]), sum(1 for q in questions if q["type"] != "short_answer")


def record(db: Session, student: User, content_id: str, body: QuizAttemptIn) -> QuizAttempt:
    """Save one try. The quiz is the version the student was given, and the score is worked out here from its answers."""
    pinned = pinned_for(db, student.id, content_id)
    content = db.get(Content, content_id)
    if pinned is None or content is None or content.format != "quiz":
        raise ProblemError(404, "not_found", "No such quiz.")
    answers, score, total = grade(db.get(ContentVersion, pinned.version_id).material["body"]["questions"], body)
    attempt = QuizAttempt(id=new_id("qat"), student_id=student.id, content_id=content_id, version_id=pinned.version_id,
                          class_id=pinned.class_id, score=score, total=total, answers=answers)
    db.add(attempt)
    db.commit()
    return attempt


def mine(db: Session, student: User, content_id: str, cursor: str | None, limit: int) -> dict:
    stmt = select(QuizAttempt).where(QuizAttempt.student_id == student.id, QuizAttempt.content_id == content_id)
    rows, next_cursor = paginate(db, stmt, QuizAttempt.id, cursor, limit)
    return {"items": [QuizAttemptOut.model_validate(a) for a in rows], "next_cursor": next_cursor}


def of_my_classes(db: Session, teacher: User, content_id: str, cursor: str | None, limit: int) -> dict:
    """Every try at this quiz by students in the teacher's own classes, with the student's name."""
    content = db.get(Content, content_id)
    if content is None or content.owner_id != teacher.id or content.format != "quiz":
        raise ProblemError(404, "not_found", "No such quiz.")
    stmt = select(QuizAttempt).join(Class, Class.id == QuizAttempt.class_id).where(
        QuizAttempt.content_id == content_id, Class.owner_id == teacher.id)
    rows, next_cursor = paginate(db, stmt, QuizAttempt.id, cursor, limit)
    students = {u.id: u for u in db.scalars(select(User).where(User.id.in_([a.student_id for a in rows])))}
    items = [TeacherQuizAttemptOut(**QuizAttemptOut.model_validate(a).model_dump(), class_id=a.class_id,
                                   student=StudentRef(id=a.student_id, display_name=students[a.student_id].display_name)) for a in rows]
    return {"items": items, "next_cursor": next_cursor}
