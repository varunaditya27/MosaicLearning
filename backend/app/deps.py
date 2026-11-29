from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.config import Settings
from app.db import get_db
from app.errors import ProblemError
from app.models import User
from app.security import read_token

SESSION_COOKIE = "mosaic_session"
REFRESH_COOKIE = "mosaic_refresh"
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def get_settings_dep(request: Request) -> Settings:
    return request.app.state.settings


def get_engine(request: Request):
    return request.app.state.engine


def get_ai(request: Request):
    return request.app.state.ai


def require_csrf(request: Request) -> None:
    """Every state-changing request carries X-Requested-With: mosaic, including login and register."""
    if request.method in UNSAFE_METHODS and request.headers.get("x-requested-with") != "mosaic":
        raise ProblemError(403, "forbidden", "Missing the X-Requested-With header.")


def current_user(
    request: Request, db: Session = Depends(get_db), settings: Settings = Depends(get_settings_dep)
) -> User:
    token = read_token(request.cookies.get(SESSION_COOKIE), "session", settings.secret_key.get_secret_value())
    user = db.get(User, token[0]) if token else None
    if user is None or user.session_epoch != token[1]:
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
