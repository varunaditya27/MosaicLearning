from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from fastapi import Response as HttpResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import current_user, student_only, teacher_only
from app.errors import ProblemError
from app.models import Class, ClassMember, Content, PublishedMaterial, User
from app.schemas.base import Page
from app.schemas.classes import ClassMemberOut, ClassOut, CreateClassRequest, JoinClassRequest, PublishedMaterialOut
from app.services.classes import (
    class_out, get_class, get_owned_class, is_member, member_counts, new_join_code,
)
from app.services.pagination import paginate
from app.ids import new_id

router = APIRouter(tags=["classes"])
Limit = Query(20, ge=1, le=100)
EXCLUDE = {"response_model_exclude_unset": True}


@router.post("/classes", response_model=ClassOut, status_code=201, **EXCLUDE)
def create_class(body: CreateClassRequest, teacher: User = Depends(teacher_only), db: Session = Depends(get_db)) -> ClassOut:
    cls = Class(id=new_id("cls"), name=body.name.strip(), grade=body.grade, subject=body.subject,
                owner_id=teacher.id, join_code=new_join_code(db))
    db.add(cls)
    db.commit()
    return class_out(cls, 0, teacher)


@router.get("/classes", response_model=Page[ClassOut], **EXCLUDE)
def list_classes(cursor: str | None = None, limit: int = Limit, user: User = Depends(current_user),
                 db: Session = Depends(get_db)) -> dict:
    stmt = select(Class)
    if user.role == "teacher":
        stmt = stmt.where(Class.owner_id == user.id)
    else:
        stmt = stmt.join(ClassMember, ClassMember.class_id == Class.id).where(ClassMember.user_id == user.id)
    rows, next_cursor = paginate(db, stmt, Class.id, cursor, limit)
    counts = member_counts(db, [c.id for c in rows])
    return {"items": [class_out(c, counts.get(c.id, 0), user) for c in rows], "next_cursor": next_cursor}


@router.post("/classes/join", response_model=ClassOut, **EXCLUDE)
def join_class(body: JoinClassRequest, student: User = Depends(student_only), db: Session = Depends(get_db)) -> ClassOut:
    cls = db.scalar(select(Class).where(Class.join_code == body.code.upper()))
    if cls is None:
        raise ProblemError(404, "not_found", "That code does not match a class.")
    if not is_member(db, cls.id, student.id):
        db.add(ClassMember(class_id=cls.id, user_id=student.id))
        db.commit()
    return class_out(cls, member_counts(db, [cls.id]).get(cls.id, 0), student)


@router.post("/classes/{class_id}/rotate-code", response_model=ClassOut, **EXCLUDE)
def rotate_code(class_id: str, teacher: User = Depends(teacher_only), db: Session = Depends(get_db)) -> ClassOut:
    cls = get_owned_class(db, class_id, teacher)
    cls.join_code = new_join_code(db)
    db.commit()
    return class_out(cls, member_counts(db, [cls.id]).get(cls.id, 0), teacher)


@router.get("/classes/{class_id}/members", response_model=Page[ClassMemberOut])
def list_members(class_id: str, cursor: str | None = None, limit: int = Limit, teacher: User = Depends(teacher_only),
                 db: Session = Depends(get_db)) -> dict:
    cls = get_owned_class(db, class_id, teacher)
    stmt = select(ClassMember).where(ClassMember.class_id == cls.id)
    rows, next_cursor = paginate(db, stmt, ClassMember.user_id, cursor, limit, newest_first=False)
    names = dict(db.execute(select(User.id, User.display_name).where(User.id.in_([m.user_id for m in rows]))).all())
    items = [ClassMemberOut(user_id=m.user_id, display_name=names[m.user_id], joined_at=m.joined_at) for m in rows]
    return {"items": items, "next_cursor": next_cursor}


@router.delete("/classes/{class_id}/members/{user_id}", status_code=204)
def remove_member(class_id: str, user_id: str, user: User = Depends(current_user), db: Session = Depends(get_db)) -> HttpResponse:
    cls = get_class(db, class_id)
    if cls.owner_id != user.id and user_id != user.id:
        raise ProblemError(403, "forbidden", "You can remove only yourself from a class.")
    member = db.get(ClassMember, (class_id, user_id))
    if member is None:
        raise ProblemError(404, "not_found", "That person is not in this class.")
    db.delete(member)
    db.commit()
    return HttpResponse(status_code=204)


@router.get("/classes/{class_id}/materials", response_model=Page[PublishedMaterialOut])
def list_class_materials(class_id: str, cursor: str | None = None, limit: int = Limit, user: User = Depends(current_user),
                         db: Session = Depends(get_db)) -> dict:
    cls = get_class(db, class_id)
    if cls.owner_id != user.id and not is_member(db, class_id, user.id):
        raise ProblemError(403, "forbidden", "This class is not yours.")
    stmt = select(PublishedMaterial).where(PublishedMaterial.class_id == class_id)
    rows, next_cursor = paginate(db, stmt, PublishedMaterial.content_id, cursor, limit)
    contents = {c.id: c for c in db.scalars(select(Content).where(Content.id.in_([r.content_id for r in rows])))}
    items = [
        PublishedMaterialOut(content_id=r.content_id, version_id=r.version_id, class_id=r.class_id,
                             format=contents[r.content_id].format, title=contents[r.content_id].title,
                             published_at=r.published_at)
        for r in rows
    ]
    return {"items": items, "next_cursor": next_cursor}
