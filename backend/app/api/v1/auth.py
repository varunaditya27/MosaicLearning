from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, Depends, Request
from fastapi import Response as HttpResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import get_db
from app.deps import REFRESH_COOKIE, SESSION_COOKIE, current_user, get_settings_dep
from app.errors import ProblemError
from app.ids import new_id
from app.models import User
from app.schemas.auth import LoginRequest, RegisterRequest, UserOut
from app.security import hash_password, make_token, read_token, verify_password

router = APIRouter(tags=["auth"])
REFRESH_PATH = "/api/v1/auth/refresh"


def _set_cookies(response: HttpResponse, user_id: str, settings: Settings) -> None:
    secret = settings.secret_key.get_secret_value()
    session = timedelta(minutes=settings.session_minutes)
    refresh = timedelta(days=settings.refresh_days)
    response.set_cookie(SESSION_COOKIE, make_token(user_id, "session", session, secret), max_age=int(session.total_seconds()),
                        httponly=True, secure=settings.cookie_secure, samesite="lax", path="/")
    response.set_cookie(REFRESH_COOKIE, make_token(user_id, "refresh", refresh, secret), max_age=int(refresh.total_seconds()),
                        httponly=True, secure=settings.cookie_secure, samesite="strict", path=REFRESH_PATH)


def _clear_cookies(response: HttpResponse) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/")
    response.delete_cookie(REFRESH_COOKIE, path=REFRESH_PATH)


@router.post("/auth/register", response_model=UserOut, status_code=201)
def register(body: RegisterRequest, response: HttpResponse, db: Session = Depends(get_db),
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
    _set_cookies(response, user.id, settings)
    return user


@router.post("/auth/login", response_model=UserOut)
def login(body: LoginRequest, response: HttpResponse, db: Session = Depends(get_db),
          settings: Settings = Depends(get_settings_dep)) -> User:
    user = db.scalar(select(User).where(User.email == body.email.lower()))
    if not verify_password(body.password, user.password_hash if user else None):
        raise ProblemError(401, "unauthenticated", "Wrong email or password.")
    _set_cookies(response, user.id, settings)
    return user


@router.post("/auth/logout", status_code=204)
def logout() -> HttpResponse:
    response = HttpResponse(status_code=204)
    _clear_cookies(response)
    return response


@router.post("/auth/refresh", status_code=204)
def refresh(request: Request, db: Session = Depends(get_db), settings: Settings = Depends(get_settings_dep)) -> HttpResponse:
    user_id = read_token(request.cookies.get(REFRESH_COOKIE), "refresh", settings.secret_key.get_secret_value())
    if user_id is None or db.get(User, user_id) is None:
        raise ProblemError(401, "unauthenticated", "Sign in to continue.")
    response = HttpResponse(status_code=204)
    _set_cookies(response, user_id, settings)
    return response


@router.get("/users/me", response_model=UserOut)
def get_me(user: User = Depends(current_user)) -> User:
    return user


@router.delete("/users/me", status_code=204)
def delete_me(user: User = Depends(current_user), db: Session = Depends(get_db)) -> HttpResponse:
    db.delete(user)  # the database cascades to classes, memberships, content and reviews
    db.commit()
    response = HttpResponse(status_code=204)
    _clear_cookies(response)
    return response
