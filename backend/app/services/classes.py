from __future__ import annotations

import secrets

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.errors import ProblemError
from app.models import Class, ClassMember, User
from app.schemas.classes import ClassOut

# No 0, O, 1 or I, so a code read aloud or from a board is not mistaken (contracts decision 4.6).
CODE_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def new_join_code(db: Session) -> str:
    while True:
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(6))
        if db.scalar(select(Class.id).where(Class.join_code == code)) is None:
            return code


def member_counts(db: Session, class_ids: list[str]) -> dict[str, int]:
    if not class_ids:
        return {}
    rows = db.execute(
        select(ClassMember.class_id, func.count()).where(ClassMember.class_id.in_(class_ids)).group_by(ClassMember.class_id)
    )
    return {class_id: count for class_id, count in rows}


def class_out(cls: Class, count: int, viewer: User) -> ClassOut:
    """`join_code` is set only for the owning teacher, so it is left out of the response for everyone else."""
    extra = {"join_code": cls.join_code} if cls.owner_id == viewer.id else {}
    return ClassOut(
        id=cls.id, name=cls.name, grade=cls.grade, subject=cls.subject, owner_id=cls.owner_id,
        member_count=count, created_at=cls.created_at, **extra,
    )


def get_class(db: Session, class_id: str) -> Class:
    cls = db.get(Class, class_id)
    if cls is None:
        raise ProblemError(404, "not_found", "No such class.")
    return cls


def get_owned_class(db: Session, class_id: str, user: User) -> Class:
    cls = get_class(db, class_id)
    if cls.owner_id != user.id:
        raise ProblemError(403, "forbidden", "Only the teacher who owns this class can do this.")
    return cls


def is_member(db: Session, class_id: str, user_id: str) -> bool:
    return db.get(ClassMember, (class_id, user_id)) is not None
