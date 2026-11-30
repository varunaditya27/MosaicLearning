from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, Depends, Request
from fastapi import Response as HttpResponse
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import get_db
from app.deps import current_user, get_settings_dep
from app.errors import ProblemError
from app.ids import new_id
from app.models import LoginFailure, User
from app.models.base import now
from app.schemas.auth import LoginRequest, RegisterRequest, UserOut
from app.security import hash_password, needs_rehash, verify_password
from app.services import sessions

router = APIRouter(tags=["auth"])


@router.post("/auth/register", response_model=UserOut, status_code=201)
def register(body: RegisterRequest, request: Request, response: HttpResponse, db: Session = Depends(get_db),
             settings: Settings = Depends(get_settings_dep)) -> User:
    email = body.email.lower()
    user = User(id=new_id("usr"), email=email, password_hash=hash_password(body.password),
                display_name=body.display_name.strip(), role=body.role)
    if db.scalar(select(User.id).where(User.email == email)):
        raise ProblemError(409, "conflict", "An account with this email already exists.")
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ProblemError(409, "conflict", "An account with this email already exists.") from None
    sessions.end(db, request.cookies.get(sessions.COOKIE))
    sessions.start(db, user, response, settings)
    return user


def _throttle(db: Session, email: str, settings: Settings) -> None:
    """Too many wrong passwords for one email in the window pauses sign-in for it, even with the right password, so
    guessing cannot continue. Counted per email, not per address: every request reaches the backend through the proxy."""
    window = timedelta(minutes=settings.login_failure_window_minutes)
    since = now() - window
    db.execute(delete(LoginFailure).where(LoginFailure.failed_at < since))
    failures = db.scalars(select(LoginFailure.failed_at).where(LoginFailure.email == email, LoginFailure.failed_at >= since)
                          .order_by(LoginFailure.failed_at)).all()
    if len(failures) >= settings.login_failures_allowed:
        wait = int((failures[0] + window - now()).total_seconds()) + 1
        raise ProblemError(429, "rate_limited", "Too many wrong passwords. Wait a few minutes, then try again.",
                           retryable=True, retry_after_seconds=max(wait, 1))


@router.post("/auth/login", response_model=UserOut)
def login(body: LoginRequest, request: Request, response: HttpResponse, db: Session = Depends(get_db),
          settings: Settings = Depends(get_settings_dep)) -> User:
    email = body.email.lower()
    _throttle(db, email, settings)
    user = db.scalar(select(User).where(User.email == email))
    if not verify_password(body.password, user.password_hash if user else None):
        db.add(LoginFailure(email=email, failed_at=now()))
        db.commit()
        raise ProblemError(401, "unauthenticated", "Wrong email or password.")
    db.execute(delete(LoginFailure).where(LoginFailure.email == email))
    if needs_rehash(user.password_hash):
        user.password_hash = hash_password(body.password)
    sessions.end(db, request.cookies.get(sessions.COOKIE))  # the browser's earlier session, if any, ends here
    sessions.start(db, user, response, settings)
    return user


@router.post("/auth/logout", status_code=204)
def logout(request: Request, db: Session = Depends(get_db)) -> HttpResponse:
    sessions.end(db, request.cookies.get(sessions.COOKIE))
    response = HttpResponse(status_code=204)
    sessions.clear_cookie(response)
    return response


@router.post("/auth/logout-all", status_code=204)
def logout_all(user: User = Depends(current_user), db: Session = Depends(get_db)) -> HttpResponse:
    sessions.end_all(db, user.id)
    response = HttpResponse(status_code=204)
    sessions.clear_cookie(response)
    return response


@router.get("/users/me", response_model=UserOut)
def get_me(user: User = Depends(current_user)) -> User:
    return user


@router.delete("/users/me", status_code=204)
def delete_me(user: User = Depends(current_user), db: Session = Depends(get_db)) -> HttpResponse:
    db.delete(user)  # the database cascades to classes, memberships, content and reviews
    db.commit()
    response = HttpResponse(status_code=204)
    sessions.clear_cookie(response)
    return response
