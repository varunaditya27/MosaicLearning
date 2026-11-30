"""Student chats with Mira: conversations, messages, and the answer job that asks the AI service."""

from __future__ import annotations

import hashlib
import logging
import threading

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.clients.ai import AiClient
from app.errors import ProblemError, problem
from app.ids import new_id
from app.models import ClassMember, Conversation, Job, Message, User
from app.models.base import now
from app.schemas.conversations import ConversationOut, CreateConversationRequest, MessageOut, PostMessageRequest

log = logging.getLogger(__name__)
HISTORY = 6  # the AI service takes the last 6 messages (contract)
STAGES = {"curriculum.started": "curriculum", "teaching.started": "teaching", "content.started": "content",
          "review.started": "review"}


def conversation_out(c: Conversation) -> ConversationOut:
    extra = {k: v for k, v in (("class_id", c.class_id), ("concept_id", c.concept_id)) if v}
    return ConversationOut(id=c.id, title=c.title, visibility=c.visibility, grade=c.grade, subject=c.subject,
                           message_count=c.message_count, created_at=c.created_at, updated_at=c.updated_at, **extra)


def message_out(m: Message) -> MessageOut:
    body = {"text": m.text} if m.role == "user" else {"material": m.material}
    return MessageOut(id=m.id, role=m.role, created_at=m.created_at, **body)


def create(db: Session, student: User, body: CreateConversationRequest) -> Conversation:
    visibility = body.visibility or ("class" if body.class_id else "private")
    if visibility == "class" and not body.class_id:
        raise ProblemError(400, "validation_failed", "A class chat needs a class_id.",
                           errors=[{"field": "/class_id", "message": "is required for a class chat"}])
    if body.class_id and db.get(ClassMember, (body.class_id, student.id)) is None:
        raise ProblemError(404, "not_found", "You are not in that class.")
    conv = Conversation(id=new_id("cnv"), student_id=student.id, class_id=body.class_id, visibility=visibility,
                        grade=body.grade, subject=body.subject, concept_id=body.concept_id,
                        title=(body.title or "").strip() or "New chat", message_count=0)
    db.add(conv)
    db.commit()
    return conv


def own(db: Session, conversation_id: str, student: User) -> Conversation:
    conv = db.get(Conversation, conversation_id)
    if conv is None or conv.student_id != student.id:
        raise ProblemError(404, "not_found", "No such chat.")
    return conv


def ask(db: Session, conv: Conversation, body: PostMessageRequest, key: str, sessions: sessionmaker, ai: AiClient) -> Job:
    """Store the question and start the job that answers it. The same Idempotency-Key and question return the same job."""
    fingerprint = hashlib.sha256(f"{conv.id}\n{body.model_dump_json()}".encode()).hexdigest()
    same_key = db.scalar(select(Job).where(Job.owner_id == conv.student_id, Job.idempotency_key == key))
    if same_key:
        if same_key.fingerprint != fingerprint:
            raise ProblemError(409, "idempotency_conflict", "That Idempotency-Key was used for a different request.")
        return same_key
    busy = db.scalar(select(Job).where(Job.conversation_id == conv.id, Job.status.in_(("queued", "running"))))
    if busy:
        raise ProblemError(409, "conflict", "Mira is still answering your last question.")
    if conv.message_count == 0 and conv.title == "New chat":
        conv.title = body.text.strip()[:120]
    db.add(Message(id=new_id("msg"), conversation_id=conv.id, role="user", text=body.text))
    conv.message_count += 1
    conv.updated_at = now()
    job = Job(id=new_id("job"), owner_id=conv.student_id, conversation_id=conv.id, type="answer",
              idempotency_key=key, fingerprint=fingerprint)
    db.add(job)
    db.commit()
    request = {"output_language": body.output_language, "allow_ungrounded": body.allow_ungrounded}
    threading.Thread(target=_run, args=(sessions, ai, job.id, request), daemon=True, name=job.id).start()
    return job


def _history(db: Session, conv: Conversation) -> tuple[str, list[dict]]:
    """The question just asked, and up to 6 messages before it, oldest first, in the AI service's shape."""
    rows = db.scalars(select(Message).where(Message.conversation_id == conv.id)
                      .order_by(Message.id.desc()).limit(HISTORY + 1)).all()[::-1]
    question, earlier = rows[-1].text, rows[:-1]
    history = []
    for m in earlier:
        if m.role == "user":
            history.append({"role": "user", "content": m.text[:4000]})
        else:
            answer = m.material["body"].get("answer_md") or "The textbook does not cover this."
            history.append({"role": "assistant", "content": answer[:4000]})
    return question, history


def _cancelled(sessions: sessionmaker, job_id: str) -> bool:
    with sessions() as db:
        return db.get(Job, job_id).status == "cancelled"


def _run(sessions: sessionmaker, ai: AiClient, job_id: str, request: dict) -> None:
    with sessions() as db:
        job = db.get(Job, job_id)
        conv = db.get(Conversation, job.conversation_id)
        try:
            job.status = "running"
            db.commit()
            question, history = _history(db, conv)
            body = {"question": question, "grade": conv.grade, "subject": conv.subject, "history": history, **request}
            if conv.concept_id:
                body["concept_id"] = conv.concept_id
            events = ai.answer(body)
            try:
                for event in events:
                    if _cancelled(sessions, job_id):
                        return  # closing the stream below tells the AI service to stop
                    if event["event"] in STAGES:
                        job.stage = STAGES[event["event"]]
                        db.commit()
                    elif event["event"] == "error":
                        job.status, job.stage, job.error = "failed", None, event["error"]
                        db.commit()
                        return
                    elif event["event"] == "result":
                        _finish(db, job, conv, event["data"]["materials"][0])
                        return
            finally:
                events.close()
            raise ProblemError(503, "upstream_unavailable", "The answer stream ended early.", retryable=True)
        except ProblemError as exc:
            db.rollback()
            _fail(db, job_id, exc.body)
        except Exception:
            log.exception("answer job %s failed", job_id)
            db.rollback()
            _fail(db, job_id, problem(500, "internal_error", retryable=True))


def _finish(db: Session, job: Job, conv: Conversation, material: dict) -> None:
    db.refresh(job)
    if job.status == "cancelled":
        return
    message = Message(id=new_id("msg"), conversation_id=conv.id, role="assistant", material=material)
    db.add(message)
    conv.message_count += 1
    conv.updated_at = now()
    job.status, job.stage = "completed", None
    job.result = {"kind": "message", "conversation_id": conv.id, "message_id": message.id}
    db.commit()


def _fail(db: Session, job_id: str, error: dict) -> None:
    job = db.get(Job, job_id)
    if job.status != "cancelled":
        job.status, job.stage, job.error = "failed", None, error
        db.commit()
