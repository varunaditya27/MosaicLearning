"""Student chats with Mira, and the teacher's read-only view of class chats (with the student's name, P27)."""

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Header, Query, Request
from fastapi import Response as HttpResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clients.ai import AiClient
from app.db import get_db
from app.deps import get_ai, student_only, teacher_only
from app.errors import ProblemError
from app.models import Conversation, Message, User
from app.schemas.base import Page
from app.schemas.conversations import (
    ConversationOut, CreateConversationRequest, MessageOut, PostMessageRequest, TeacherConversationOut,
    UpdateConversationRequest,
)
from app.schemas.submissions import JobOut
from app.services.classes import get_owned_class
from app.services.conversations import ask, conversation_out, create, message_out, own
from app.services.pagination import paginate
from app.services.revisions import job_out

router = APIRouter(tags=["conversations"])
Limit = Query(20, ge=1, le=100)
EXCLUDE = {"response_model_exclude_unset": True}
CONVERSATION_ID = r"^cnv_[A-Za-z0-9]+$"


@router.post("/conversations", response_model=ConversationOut, status_code=201, **EXCLUDE)
def create_conversation(body: CreateConversationRequest, student: User = Depends(student_only),
                        db: Session = Depends(get_db)) -> ConversationOut:
    return conversation_out(create(db, student, body))


@router.get("/conversations", response_model=Page[ConversationOut], **EXCLUDE)
def list_conversations(cursor: str | None = None, limit: int = Limit, student: User = Depends(student_only),
                       db: Session = Depends(get_db)) -> dict:
    rows, next_cursor = paginate(db, select(Conversation).where(Conversation.student_id == student.id),
                                 Conversation.id, cursor, limit)
    return {"items": [conversation_out(c) for c in rows], "next_cursor": next_cursor}


@router.get("/conversations/{conversation_id}", response_model=ConversationOut, **EXCLUDE)
def get_conversation(conversation_id: str, student: User = Depends(student_only), db: Session = Depends(get_db)) -> ConversationOut:
    return conversation_out(own(db, conversation_id, student))


@router.patch("/conversations/{conversation_id}", response_model=ConversationOut, **EXCLUDE)
def update_conversation(conversation_id: str, body: UpdateConversationRequest, student: User = Depends(student_only),
                        db: Session = Depends(get_db)) -> ConversationOut:
    conv = own(db, conversation_id, student)
    if body.visibility == "class" and not conv.class_id:
        raise ProblemError(400, "validation_failed", "Only a chat started in a class can be shared with it.",
                           errors=[{"field": "/visibility", "message": "needs a chat with a class_id"}])
    conv.visibility = body.visibility
    db.commit()
    return conversation_out(conv)


@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation(conversation_id: str, student: User = Depends(student_only), db: Session = Depends(get_db)) -> HttpResponse:
    db.delete(own(db, conversation_id, student))
    db.commit()
    return HttpResponse(status_code=204)


def _messages(db: Session, conversation_id: str, cursor: str | None, limit: int) -> dict:
    rows, next_cursor = paginate(db, select(Message).where(Message.conversation_id == conversation_id),
                                 Message.id, cursor, limit, newest_first=False)
    return {"items": [message_out(m) for m in rows], "next_cursor": next_cursor}


@router.get("/conversations/{conversation_id}/messages", response_model=Page[MessageOut], **EXCLUDE)
def list_messages(conversation_id: str, cursor: str | None = None, limit: int = Limit, student: User = Depends(student_only),
                  db: Session = Depends(get_db)) -> dict:
    return _messages(db, own(db, conversation_id, student).id, cursor, limit)


@router.post("/conversations/{conversation_id}/messages", response_model=JobOut, status_code=202, **EXCLUDE)
def post_message(conversation_id: str, body: PostMessageRequest, request: Request,
                 idempotency_key: UUID = Header(alias="Idempotency-Key"), student: User = Depends(student_only),
                 db: Session = Depends(get_db), ai: AiClient = Depends(get_ai)) -> JobOut:
    conv = own(db, conversation_id, student)
    return job_out(ask(db, conv, body, str(idempotency_key), request.app.state.sessions, ai))


def _class_chat(db: Session, class_id: str, teacher: User, conversation_id: str | None = None):
    get_owned_class(db, class_id, teacher)
    stmt = select(Conversation).where(Conversation.class_id == class_id, Conversation.visibility == "class")
    return stmt.where(Conversation.id == conversation_id) if conversation_id else stmt


@router.get("/teacher/classes/{class_id}/conversations", response_model=Page[TeacherConversationOut], **EXCLUDE)
def list_class_conversations(class_id: str, cursor: str | None = None, limit: int = Limit,
                             teacher: User = Depends(teacher_only), db: Session = Depends(get_db)) -> dict:
    rows, next_cursor = paginate(db, _class_chat(db, class_id, teacher), Conversation.id, cursor, limit)
    names = dict(db.execute(select(User.id, User.display_name).where(User.id.in_([c.student_id for c in rows]))).all())
    items = [TeacherConversationOut(id=c.id, student_name=names[c.student_id], title=c.title, message_count=c.message_count,
                                    updated_at=c.updated_at, **({"concept_id": c.concept_id} if c.concept_id else {}))
             for c in rows]
    return {"items": items, "next_cursor": next_cursor}


@router.get("/teacher/classes/{class_id}/conversations/{conversation_id}/messages", response_model=Page[MessageOut], **EXCLUDE)
def list_class_conversation_messages(class_id: str, conversation_id: str, cursor: str | None = None, limit: int = Limit,
                                     teacher: User = Depends(teacher_only), db: Session = Depends(get_db)) -> dict:
    # 404, never 403, for a private, deleted or other-class chat, so a teacher cannot learn that it exists (contract).
    if db.scalar(_class_chat(db, class_id, teacher, conversation_id)) is None:
        raise ProblemError(404, "not_found", "No such chat in this class.")
    return _messages(db, conversation_id, cursor, limit)
