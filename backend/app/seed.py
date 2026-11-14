"""Development seed: two demo accounts, one class and three example materials. Run: python -m app.seed

All of it is invented example data (see docs/DEV-CREDENTIALS.md). The materials are not curriculum content:
they are ungrounded and carry no concept ids or citations.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import make_sessionmaker
from app.ids import new_id
from app.models import Class, ClassMember, Content, ContentVersion, PublishedMaterial, Review, User
from app.security import hash_password

PASSWORD = "mosaic123"
TEACHER_EMAIL = "teacher@mosaic.test"
STUDENT_EMAIL = "student@mosaic.test"
JOIN_CODE = "K7M2QX"

# An invented lecture, so "ask for changes" has something to regenerate from.
SOURCE = {"transcript_text": "Today we learn how plants make their own food. Plants take in sunlight, water and air. "
          "They use the sunlight as energy to turn water and carbon dioxide into food. Animals cannot do this, so animals "
          "eat plants or eat other animals. (Invented example lecture.)",
          "grade": 7, "subject": "science", "output_language": "en"}

SCORES = {k: 0.9 for k in ("curriculum_alignment", "factual_accuracy", "completeness", "age_appropriateness", "clarity", "language_quality")}


def material(format: str, body: dict, *, passed: bool = True) -> dict:
    review = {"passed": passed, "scores": SCORES, "attempts": 1 if passed else 5,
              "issues": [] if passed else [{"criterion": "completeness", "message": "The example is missing a worked step."}]}
    return {"format": format, "output_language": "en", "grounded": False, "concept_ids": [], "citations": [],
            "review": review, "body": body}


NOTES = {"title": "Example notes: how plants make food", "sections": [
    {"heading": "The idea", "body_md": "Plants make their own food. They use **sunlight**, water and air."},
    {"heading": "Why it matters", "body_md": "Animals, including people, eat plants or eat animals that ate plants."}]}
QUIZ = {"questions": [
    {"type": "mcq", "prompt": "What do plants need to make food?", "options": ["Sunlight", "Moonlight", "Sand", "Plastic"],
     "answer_index": 0, "explanation": "Plants use sunlight as the energy to make food."},
    {"type": "true_false", "prompt": "Plants eat other plants.", "answer": False,
     "explanation": "Plants make their own food instead of eating."},
    {"type": "short_answer", "prompt": "Name one thing a plant takes in from the air.", "answer": "Carbon dioxide",
     "explanation": "Plants take in carbon dioxide through tiny holes in their leaves."}]}
SLIDES = {"deck_title": "Example slides: plants and food", "slides": [
    {"title": "Plants make food", "bullets": ["They use sunlight", "They use water", "They use air"],
     "explanation": "Plants make their own food, so they do not need to eat.", "example": "", "question": "", "answer": ""},
    {"title": "Why it matters", "bullets": ["Animals depend on plants", "Plants give us oxygen"], "explanation": "",
     "example": "A cow eats grass, and grass made that food from sunlight.",
     "question": "Why do animals depend on plants?", "answer": "Plants make the food that animals eat."}]}


def seed(db: Session) -> bool:
    if db.scalar(select(User.id).where(User.email == TEACHER_EMAIL)):
        return False
    teacher = User(id=new_id("usr"), email=TEACHER_EMAIL, password_hash=hash_password(PASSWORD), display_name="Ms. Rao", role="teacher")
    student = User(id=new_id("usr"), email=STUDENT_EMAIL, password_hash=hash_password(PASSWORD), display_name="Asha", role="student")
    cls = Class(id=new_id("cls"), name="Class 7A Science (example)", grade=7, subject="science", owner_id=teacher.id, join_code=JOIN_CODE)
    db.add_all([teacher, student])
    db.flush()  # no ORM relationships, so insert order is ours: users, then what points at them
    db.add(cls)
    db.flush()
    db.add(ClassMember(class_id=cls.id, user_id=student.id))

    for format, title, body, passed, published in (
        ("notes", "Example notes: how plants make food", NOTES, True, False),
        ("quiz", "Example quiz: plants and food", QUIZ, True, True),
        ("slides", "Example slides: plants and food", SLIDES, False, False),
    ):
        content = Content(id=new_id("cnt"), owner_id=teacher.id, origin="lecture_derived", format=format, title=title, source=SOURCE)
        version = ContentVersion(id=new_id("ver"), content_id=content.id, version_number=1, source="generated",
                                 status="approved" if published else "generated", material=material(format, body, passed=passed))
        db.add(content)
        db.flush()
        db.add(version)
        db.flush()
        db.add(Review(id=new_id("rev"), teacher_id=teacher.id, content_id=content.id, version_id=version.id,
                      status="approved" if published else "pending", ai_review_passed=passed))
        if published:
            db.add(PublishedMaterial(content_id=content.id, class_id=cls.id, version_id=version.id))
    db.commit()
    return True


if __name__ == "__main__":
    engine, sessions = make_sessionmaker(get_settings().database_url)
    with sessions() as session:
        print("Seeded the demo data." if seed(session) else "Demo data already present; nothing changed.")
    engine.dispose()
