from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import get_db
from app.errors import ProblemError
from app.models import User
from app.services import sessions

UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def get_settings_dep(request: Request) -> Settings:
    return request.app.state.settings


def get_ai(request: Request):
    return request.app.state.ai


def require_csrf(request: Request) -> None:
    """Every state-changing request carries X-Requested-With: mosaic, including login and register."""
    if request.method in UNSAFE_METHODS and request.headers.get("x-requested-with") != "mosaic":
        raise ProblemError(403, "forbidden", "Missing the X-Requested-With header.")


def current_user(
    request: Request, db: Session = Depends(get_db), settings: Settings = Depends(get_settings_dep)
) -> User:
    session = sessions.find(db, request.cookies.get(sessions.COOKIE), settings)
    user = db.get(User, session.user_id) if session else None
    if user is None:
        raise ProblemError(401, "unauthenticated", "Sign in to continue.")
    return user


def require_role(role: str) -> Callable[[User], User]:
    def check(user: User = Depends(current_user)) -> User:
        if user.role != role:
            raise ProblemError(403, "forbidden", f"This is for {role}s.")
        return user

    return check


teacher_only = require_role("teacher")
student_only = require_role("student")


def get_engine(request: Request, teacher: User = Depends(teacher_only)):
    """The content engine, acting for the signed-in teacher: it shows each teacher only their own jobs and lectures."""
    return request.app.state.engine.as_teacher(teacher.id)
