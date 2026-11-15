"""Development seed: a whole invented school. Run: python -m app.seed_demo [--reset]

Three teachers, six classes, thirty students, eleven short example topics in four formats, and every state a teacher or
student can meet: drafts, pending, approved (shared and not shared), changes requested, a revised version, a completed and
a failed revision job, quiz tries. It builds on the small seed in app/seed.py, which the tests use.

All of it is invented example data (see docs/DEV-CREDENTIALS.md). The materials are not curriculum content: they are
ungrounded, carry no concept ids or citations, and slide decks have no PDF. The same data is made on every run.
"""

from __future__ import annotations

import argparse
import hashlib
import random
import uuid
from datetime import timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.db import make_sessionmaker
from app.errors import problem
from app.ids import new_id
from app.models import Class, ClassMember, Content, ContentVersion, Job, PublishedMaterial, QuizAttempt, Review, User
from app.models.base import now
from app.schemas.quiz import AnswerIn, QuizAttemptIn
from app.seed import JOIN_CODE, PASSWORD, STUDENT_EMAIL, TEACHER_EMAIL, material, seed
from app.security import hash_password
from app.services.materials import pdf_path
from app.services.quiz import grade

DOMAIN = "@mosaic.test"
IYER, DAS = f"iyer{DOMAIN}", f"das{DOMAIN}"


def mcq(prompt, options, answer_index, explanation):
    return {"type": "mcq", "prompt": prompt, "options": options, "answer_index": answer_index, "explanation": explanation}


def true_false(prompt, answer, explanation):
    return {"type": "true_false", "prompt": prompt, "answer": answer, "explanation": explanation}


def short(prompt, answer, explanation):
    return {"type": "short_answer", "prompt": prompt, "answer": answer, "explanation": explanation}


# key: (title, subject, grade, [(section heading, [points])], [quiz questions: two choices and one typed answer])
TOPICS = {
    "water-cycle": ("The water cycle", "science", 7, [
        ("Water changes place", ["The sun warms water in seas and rivers.", "Warm water turns into water vapour. This is evaporation.",
                                 "Water vapour rises into the cooler air."]),
        ("Back to the ground", ["High in the air the vapour cools and forms tiny drops. This is condensation.",
                                "Many drops together make clouds.", "Drops fall as rain, hail or snow. This is precipitation."])], [
        mcq("What is it called when water turns into vapour?", ["Evaporation", "Condensation", "Precipitation", "Freezing"], 0,
            "Evaporation is water turning into vapour."),
        true_false("Clouds are made of many tiny water drops.", True, "Clouds form when vapour cools into tiny drops."),
        short("Name one form of precipitation.", "Rain", "Rain, hail and snow are all precipitation.")]),
    "cells": ("Cells", "science", 8, [
        ("Parts of a cell", ["The nucleus controls what the cell does.", "The cell membrane controls what goes in and out.",
                             "The cytoplasm is the jelly-like fluid where the parts sit."]),
        ("Plant and animal cells", ["Plant cells have a cell wall. Animal cells do not.", "Plant cells have chloroplasts for making food.",
                                    "Both kinds of cell have a nucleus and a cell membrane."])], [
        mcq("Which part controls what the cell does?", ["Nucleus", "Cell wall", "Cytoplasm", "Chloroplast"], 0,
            "The nucleus controls the cell."),
        true_false("Animal cells have a cell wall.", False, "Only plant cells have a cell wall."),
        short("Which part of a plant cell makes food using sunlight?", "The chloroplast", "Chloroplasts use sunlight to make food.")]),
    "states-of-matter": ("States of matter", "science", 8, [
        ("Three states", ["Solids keep their shape and their size.", "Liquids keep their size but take the shape of their container.",
                          "Gases spread out to fill any container."]),
        ("Changing state", ["Heating a solid can melt it into a liquid.", "Cooling a liquid enough can freeze it into a solid.",
                            "Heating a liquid enough can turn it into a gas."])], [
        mcq("Which state of matter takes the shape of its container but keeps its size?", ["Solid", "Liquid", "Gas", "None of them"], 1,
            "A liquid takes the shape of its container."),
        true_false("A gas keeps a fixed shape.", False, "A gas spreads out to fill its container."),
        short("What is the change from solid to liquid called?", "Melting", "A solid melts into a liquid when it is heated.")]),
    "fractions": ("Fractions", "mathematics", 6, [
        ("Parts of a fraction", ["The bottom number is the denominator. It tells how many equal parts make a whole.",
                                 "The top number is the numerator. It tells how many parts we have.",
                                 "In 3/4, the numerator is 3 and the denominator is 4."]),
        ("Equal fractions", ["1/2 and 2/4 are equal fractions.", "Multiply the top and bottom by the same number to get an equal fraction.",
                             "Half of a pizza is the same amount as two quarters."])], [
        mcq("In 3/4, which number is the denominator?", ["3", "4", "7", "1"], 1, "The denominator is the bottom number."),
        true_false("1/2 and 2/4 are equal.", True, "Multiplying the top and bottom of 1/2 by 2 gives 2/4."),
        short("Write a fraction equal to 1/2 with 4 as the denominator.", "2/4", "1/2 is the same as 2/4.")]),
    "perimeter-and-area": ("Perimeter and area", "mathematics", 6, [
        ("Perimeter", ["Perimeter is the distance around a shape.", "For a rectangle, perimeter = 2 × (length + width).",
                       "A rectangle 5 cm long and 3 cm wide has a perimeter of 16 cm."]),
        ("Area", ["Area is the space inside a shape.", "For a rectangle, area = length × width.",
                  "The same rectangle has an area of 15 square cm."])], [
        mcq("What is the area of a rectangle 4 cm long and 2 cm wide?", ["6 square cm", "8 square cm", "12 square cm", "16 square cm"], 1,
            "4 × 2 = 8."),
        true_false("Perimeter is the space inside a shape.", False, "Perimeter is the distance around a shape. Area is the space inside."),
        short("What is the perimeter of a square with sides of 3 cm?", "12 cm", "Four sides of 3 cm make 12 cm.")]),
    "linear-equations": ("Linear equations", "mathematics", 8, [
        ("Solving by balancing", ["An equation says two things are equal, like x + 5 = 12.", "Do the same thing to both sides to keep it balanced.",
                                  "Take 5 from both sides: x = 7."]),
        ("Another example", ["In 2x = 14, x is multiplied by 2.", "Divide both sides by 2.", "So x = 7."])], [
        mcq("What is x in x + 3 = 10?", ["6", "7", "13", "3"], 1, "Take 3 from both sides to get 7."),
        true_false("In 2x = 14, x equals 7.", True, "14 divided by 2 is 7."),
        short("What is x in x - 4 = 6?", "10", "Add 4 to both sides to get 10.")]),
    "percentages": ("Percentages", "mathematics", 8, [
        ("What a percentage is", ["Percent means out of 100.", "50% means 50 out of 100, which is one half.", "25% is one quarter."]),
        ("Finding a percentage", ["To find 10% of a number, divide it by 10.", "10% of 80 is 8.", "To find 50% of a number, halve it."])], [
        mcq("What is 10% of 50?", ["5", "10", "15", "50"], 0, "Divide 50 by 10 to get 5."),
        true_false("50% is the same as one half.", True, "50 out of 100 is one half."),
        short("What is 50% of 60?", "30", "Half of 60 is 30.")]),
    "nouns-and-verbs": ("Nouns and verbs", "english", 7, [
        ("Nouns", ["A noun names a person, place, thing or idea.", "In 'The girl kicked the ball', girl and ball are nouns.",
                   "Teacher, school and happiness are also nouns."]),
        ("Verbs", ["A verb tells what someone or something does or is.", "In the same sentence, kicked is the verb.",
                   "Run, sing and is are also verbs."])], [
        mcq("Which word is a noun?", ["quickly", "teacher", "jump", "happily"], 1, "A teacher is a person, so it is a noun."),
        true_false("A verb names a place.", False, "A verb tells what someone or something does or is."),
        short("Name the verb in: The bird sings.", "sings", "Sings tells what the bird does.")]),
    "adjectives": ("Adjectives", "english", 7, [
        ("What adjectives do", ["An adjective describes a noun.", "In 'a tall tree', tall is the adjective.",
                                "Adjectives can tell size, colour or how many."]),
        ("Using adjectives", ["The adjective usually comes before the noun: a red kite.", "It can also come after is or are: The kite is red.",
                              "Good writers pick adjectives that give a clear picture."])], [
        mcq("Which word is an adjective in 'a small house'?", ["small", "house", "is", "run"], 0, "Small describes the house."),
        true_false("An adjective describes a noun.", True, "That is what adjectives do."),
        short("Write one adjective that describes the sun.", "Bright", "Any describing word, such as bright, hot or yellow, works.")]),
    "active-and-passive": ("Active and passive voice", "english", 9, [
        ("Active voice", ["In active voice the subject does the action.", "Example: The chef cooked the meal.",
                          "Active sentences are usually short and direct."]),
        ("Passive voice", ["In passive voice the subject receives the action.", "Example: The meal was cooked by the chef.",
                           "Passive uses a form of 'be' and the past participle."])], [
        mcq("Which sentence is in the passive voice?", ["The cat chased the mouse.", "The mouse was chased by the cat.",
                                                       "The cat is chasing the mouse.", "The mouse ran away."], 1,
            "The subject, the mouse, receives the action."),
        true_false("In 'The chef cooked the meal', the subject does the action.", True, "The chef does the cooking, so it is active."),
        short("Rewrite in the passive: The boy kicked the ball.", "The ball was kicked by the boy.", "The ball becomes the subject.")]),
    "main-idea": ("Reading for the main idea", "english", 9, [
        ("Finding the main idea", ["The main idea is what a text is mostly about.", "Read the title and the first and last sentences first.",
                                   "Ask: what point do all the details support?"]),
        ("Checking your answer", ["A good main idea covers the whole text, not one detail.", "Details give examples, facts or reasons.",
                                  "Try to say the main idea in one sentence."])], [
        mcq("What is the main idea of a text?", ["What the text is mostly about", "The longest sentence", "The first word", "The author's name"], 0,
            "It is the point the whole text makes."),
        true_false("A main idea should cover only one small detail.", False, "A main idea covers the whole text."),
        short("Where can you look first to find the main idea?", "The title and the first and last sentences.", "They usually point to the main idea.")]),
}

# key, name, grade, subject, teacher email, join code, topics (the first is mostly approved; the second shows other states), students
CLASSES = [
    ("7a", None, 7, "science", TEACHER_EMAIL, JOIN_CODE, ["water-cycle"], ["student01", "student02", "student03", "student04", "student05"]),
    ("8a", "Class 8A Science (example)", 8, "science", TEACHER_EMAIL, "R8H3TW", ["cells", "states-of-matter"],
     ["student06", "student07", "student08", "student09", "student10"]),
    ("6a", "Class 6A Mathematics (example)", 6, "mathematics", IYER, "M6P4JC", ["fractions", "perimeter-and-area"],
     ["student16", "student17", "student18", "student19", "student20"]),
    ("8b", "Class 8B Mathematics (example)", 8, "mathematics", IYER, "Q9D5VN", ["linear-equations", "percentages"],
     ["student11", "student12", "student13", "student14", "student15", "student06", "student07"]),
    ("7b", "Class 7B English (example)", 7, "english", DAS, "B7F2XK", ["nouns-and-verbs", "adjectives"],
     ["student21", "student22", "student23", "student24", "student03"]),
    ("9a", "Class 9A English (example)", 9, "english", DAS, "T4W8ZH", ["active-and-passive", "main-idea"],
     ["student25", "student26", "student27", "student28"]),
]

FIRST = ["Aarav", "Diya", "Ishaan", "Meera", "Kabir", "Anaya", "Vihaan", "Tara", "Reyansh", "Navya", "Arjun", "Saanvi", "Rohan", "Myra", "Dev",
         "Kiara", "Yash", "Riya", "Aditya", "Pooja", "Karan", "Nisha", "Veer", "Sneha", "Neel", "Isha", "Rahul", "Zoya", "Omar"]
LAST = ["Kulkarni", "Reddy", "Pillai", "Joshi", "Bhat", "Shetty", "Gowda", "Naidu", "Chandra", "Verma", "Sinha", "Khan", "Fernandes", "Thomas", "Bose"]


def bodies(title: str, sections: list, quiz: list) -> dict[str, dict]:
    typed = next(q for q in quiz if q["type"] == "short_answer")
    slides = [{"title": heading, "bullets": points, "explanation": "", "example": "", "question": "", "answer": ""} for heading, points in sections]
    slides.append({"title": "Check yourself", "bullets": [], "explanation": "", "example": "", "question": typed["prompt"], "answer": typed["answer"]})
    return {
        "notes": {"title": f"Notes: {title}", "sections": [{"heading": h, "body_md": "\n".join(f"- {p}" for p in ps)} for h, ps in sections]},
        "explanation": {"title": f"{title}, explained", "sections": [{"heading": h, "body_md": " ".join(ps)} for h, ps in sections]},
        "quiz": {"questions": quiz},
        "slides": {"deck_title": f"{title}: slides", "slides": slides},
    }


def title_of(fmt: str, topic_title: str, body: dict) -> str:
    return f"Quiz: {topic_title}" if fmt == "quiz" else body.get("title") or body["deck_title"]


def add_material(db: Session, owner: User, fmt: str, topic_title: str, body: dict, source: dict, *, status: str, passed: bool = True,
                 publish_to: tuple[Class, ...] = (), feedback: str | None = None, job_id: str | None = None):
    content = Content(id=new_id("cnt"), owner_id=owner.id, origin="lecture_derived", format=fmt, title=title_of(fmt, topic_title, body),
                      source={**source, "job_id": job_id} if job_id else source)
    version = ContentVersion(id=new_id("ver"), content_id=content.id, version_number=1, source="generated",
                             status="approved" if status == "approved" else "generated", material=material(fmt, body, passed=passed))
    db.add(content)
    db.flush()  # no ORM relationships, so insert order is ours: content, version, review
    db.add(version)
    db.flush()
    review = Review(id=new_id("rev"), teacher_id=owner.id, content_id=content.id, version_id=version.id, status=status,
                    feedback=feedback, ai_review_passed=passed)
    db.add(review)
    db.flush()
    for cls in publish_to:
        db.add(PublishedMaterial(content_id=content.id, class_id=cls.id, version_id=version.id))
    return content, version, review


def add_job(db: Session, review: Review, *, status: str, error: dict | None = None, result: dict | None = None) -> None:
    fingerprint = hashlib.sha256(f"{review.id}\n{review.feedback}".encode()).hexdigest()
    db.add(Job(id=new_id("job"), owner_id=review.teacher_id, review_id=review.id, status=status, error=error, result=result,
               idempotency_key=str(uuid.uuid4()), fingerprint=fingerprint))


def build_class(db: Session, cls: Class, owner: User, key: str, topic_keys: list[str], extra_class: Class | None) -> None:
    for number, topic_key in enumerate(topic_keys):
        title, subject, class_grade, sections, quiz = TOPICS[topic_key]
        parts = bodies(title, sections, quiz)
        source = {"transcript_text": "(Invented example lecture.) " + " ".join(p for _, ps in sections for p in ps),
                  "grade": class_grade, "subject": subject, "output_language": "en"}

        def add(fmt: str, **kwargs):
            return add_material(db, owner, fmt, title, parts[fmt], source, **kwargs)

        if number == 0:  # the topic that is already approved
            for fmt in ("notes", "quiz", "slides"):
                shared = (cls, extra_class) if fmt == "quiz" and extra_class else (cls,)
                add(fmt, status="approved", publish_to=shared)
            add("explanation", status="pending")
        elif key == "8a":  # changes were asked for, and the new version is waiting
            _, v1, review = add("notes", status="changes_requested", feedback="Add an example from daily life.")
            content = db.get(Content, v1.content_id)
            revised = {**parts["notes"], "sections": parts["notes"]["sections"] + [
                {"heading": "An example from daily life", "body_md": "- Ice left in a warm room melts into water."}]}
            v2 = ContentVersion(id=new_id("ver"), content_id=content.id, version_number=2, source="revised", status="generated",
                                revision_feedback=review.feedback, material=material("notes", revised))
            db.add(v2)
            db.flush()
            content.latest_version_number = 2
            db.add(Review(id=new_id("rev"), teacher_id=owner.id, content_id=content.id, version_id=v2.id, status="pending", ai_review_passed=True))
            add_job(db, review, status="completed", result={"kind": "content", "items": [{"content_id": content.id, "version_id": v2.id, "format": "notes"}]})
            add("slides", status="pending", passed=False)  # did not pass the automatic check
            add("quiz", status="pending")
            add("explanation", status="pending")
        elif key == "6a":  # a request for changes whose job failed, so the review is back with the teacher
            for fmt in ("notes", "slides", "explanation"):
                add(fmt, status="pending")
            _, _, review = add("quiz", status="pending", feedback="Make the questions harder.")
            add_job(db, review, status="failed", error=problem(503, "upstream_unavailable", "The generation service is not reachable.", retryable=True))
        elif key == "8b":  # all approved, only some of it shared
            for fmt in ("notes", "quiz"):
                add(fmt, status="approved", publish_to=(cls,))
            for fmt in ("slides", "explanation"):
                add(fmt, status="approved")
        elif key == "7b":  # saved from the studio and not yet sent for review
            for fmt in ("notes", "quiz", "slides", "explanation"):
                add(fmt, status="draft", job_id="0123456789abcdef0123456789abcdef")
        else:
            for fmt in ("notes", "quiz", "slides", "explanation"):
                add(fmt, status="pending")


def add_attempts(db: Session) -> None:
    """Tries at every shared quiz by the students of the classes it is shared with, scored by the same code the app uses."""
    rng = random.Random(2026)
    clock = now() - timedelta(days=10)
    shared = db.execute(select(PublishedMaterial, ContentVersion).join(Content, Content.id == PublishedMaterial.content_id)
                        .join(ContentVersion, ContentVersion.id == PublishedMaterial.version_id)
                        .join(Class, Class.id == PublishedMaterial.class_id)
                        .where(Content.format == "quiz").order_by(Class.name, Content.title)).all()
    for published, version in shared:
        questions = version.material["body"]["questions"]
        students = db.scalars(select(User).join(ClassMember, ClassMember.user_id == User.id)
                              .where(ClassMember.class_id == published.class_id).order_by(User.email)).all()
        for student in students:
            if rng.random() < 0.25:
                continue
            skill = rng.uniform(0.3, 0.85)
            for attempt_number in range(rng.randint(1, 3)):
                chance = min(0.95, skill + 0.12 * attempt_number)
                answers = []
                for index, question in enumerate(questions):
                    if question["type"] == "short_answer":
                        if rng.random() < 0.85:
                            text = question["answer"] if rng.random() < chance else "I am not sure."
                            answers.append(AnswerIn(question_index=index, typed=text))
                    else:
                        right = question["answer_index"] if question["type"] == "mcq" else int(question["answer"])
                        options = len(question["options"]) if question["type"] == "mcq" else 2
                        pick = right if rng.random() < chance else rng.choice([i for i in range(options) if i != right])
                        answers.append(AnswerIn(question_index=index, pick=pick))
                if not answers:
                    continue
                graded, score, total = grade(questions, QuizAttemptIn(answers=answers))
                clock += timedelta(minutes=90)
                db.add(QuizAttempt(id=new_id("qat"), student_id=student.id, content_id=published.content_id, version_id=version.id,
                                   class_id=published.class_id, score=score, total=total, answers=graded, created_at=clock))
    db.flush()


def run(db: Session) -> bool:
    """Make the school. Does nothing, and returns False, if it is already there."""
    seed(db)
    if db.scalar(select(User.id).where(User.email == IYER)):
        return False
    password_hash = hash_password(PASSWORD)  # one hash for every account: they all share the development password
    teachers = {TEACHER_EMAIL: db.scalar(select(User).where(User.email == TEACHER_EMAIL))}
    students = {"student": db.scalar(select(User).where(User.email == STUDENT_EMAIL))}  # Asha, from the small seed
    new_users = []
    for email, name in ((IYER, "Mr. Iyer"), (DAS, "Ms. Das")):
        teachers[email] = User(id=new_id("usr"), email=email, password_hash=password_hash, display_name=name, role="teacher")
        new_users.append(teachers[email])
    for number in range(1, 30):
        students[f"student{number:02d}"] = User(id=new_id("usr"), email=f"student{number:02d}{DOMAIN}", password_hash=password_hash,
                                                display_name=f"{FIRST[number - 1]} {LAST[(number * 7) % len(LAST)]}", role="student")
        new_users.append(students[f"student{number:02d}"])
    db.add_all(new_users)
    db.flush()  # no ORM relationships, so insert order is ours: users, then what points at them

    classes: dict[str, Class] = {}
    for key, name, class_grade, subject, owner_email, code, _, member_names in CLASSES:
        if key == "7a":  # the class the small seed already made, with Asha in it
            cls = db.scalar(select(Class).where(Class.join_code == JOIN_CODE))
        else:
            cls = Class(id=new_id("cls"), name=name, grade=class_grade, subject=subject, owner_id=teachers[owner_email].id, join_code=code)
            db.add(cls)
            db.flush()
        classes[key] = cls
        for member in member_names:
            db.add(ClassMember(class_id=cls.id, user_id=students[member].id))
    db.flush()

    for key, _, _, _, owner_email, _, topic_keys, _ in CLASSES:
        extra = classes["8b"] if key == "6a" else None  # one of Mr. Iyer's quizzes is shared with two classes
        build_class(db, classes[key], teachers[owner_email], key, topic_keys, extra)
    add_attempts(db)
    db.commit()
    return True


def reset(db: Session, settings: Settings) -> None:
    """Delete the demo accounts (those ending in @mosaic.test) and everything that hangs off them, with their PDF files."""
    ids = db.scalars(select(User.id).where(User.email.endswith(DOMAIN))).all()
    versions = db.scalars(select(ContentVersion.id).join(Content, Content.id == ContentVersion.content_id).where(Content.owner_id.in_(ids))).all()
    db.execute(delete(User).where(User.id.in_(ids)))  # classes, material, reviews, jobs and quiz tries go with them
    db.commit()
    for version_id in versions:
        pdf_path(settings, version_id).unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Fill the database with an invented school.")
    parser.add_argument("--reset", action="store_true", help="delete the @mosaic.test accounts and their data first")
    arguments = parser.parse_args()
    settings = get_settings()
    engine, sessions = make_sessionmaker(settings.database_url)
    with sessions() as session:
        if arguments.reset:
            reset(session, settings)
        print("Seeded the demo school." if run(session) else "The demo school is already there; nothing changed.")
    engine.dispose()
