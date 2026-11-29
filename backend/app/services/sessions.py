"""Server-side sessions (contracts/DECISIONS.md P31): one row per signed-in browser, found by the hash of its cookie."""

from __future__ import annotations

from datetime import timedelta

from fastapi import Response
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import Settings
from app.ids import new_id
from app.models import User, UserSession
from app.models.base import now
from app.security import new_session_token, token_hash

COOKIE = "mosaic_session"
# The refresh cookie of the old token scheme; cleared wherever cookies are set, so browsers do not keep it.
_LEGACY = ("mosaic_refresh", "/api/v1/auth/refresh")
# last_seen_at is written at most this often, so a busy page does not write on every request.
_TOUCH_EVERY = timedelta(minutes=5)


def start(db: Session, user: User, response: Response, settings: Settings) -> None:
    """A new session and its cookie. Always a new token, so a token planted before sign-in is never promoted."""
    token, at = new_session_token(), now()
    lifetime = timedelta(days=settings.session_max_days)
    db.execute(delete(UserSession).where(UserSession.user_id == user.id, UserSession.expires_at <= at))
    db.add(UserSession(id=new_id("ses"), user_id=user.id, token_hash=token_hash(token), created_at=at, last_seen_at=at,
                       expires_at=at + lifetime))
    db.commit()
    response.set_cookie(COOKIE, token, max_age=int(lifetime.total_seconds()), httponly=True, secure=settings.cookie_secure,
                        samesite="lax", path="/")
    response.delete_cookie(*_LEGACY)


def find(db: Session, token: str | None, settings: Settings) -> UserSession | None:
    """The live session for this cookie. One that has been idle too long or reached its limit is deleted."""
    if not token:
        return None
    session = db.scalar(select(UserSession).where(UserSession.token_hash == token_hash(token)))
    if session is None:
        return None
    at = now()
    if at >= session.expires_at or at - session.last_seen_at >= timedelta(hours=settings.session_idle_hours):
        db.delete(session)
        db.commit()
        return None
    if at - session.last_seen_at >= _TOUCH_EVERY:
        session.last_seen_at = at
        db.commit()
    return session


def end(db: Session, token: str | None) -> None:
    if token:
        db.execute(delete(UserSession).where(UserSession.token_hash == token_hash(token)))
        db.commit()


def end_all(db: Session, user_id: str) -> None:
    db.execute(delete(UserSession).where(UserSession.user_id == user_id))
    db.commit()


def clear_cookie(response: Response) -> None:
    response.delete_cookie(COOKIE, path="/")
    response.delete_cookie(*_LEGACY)
