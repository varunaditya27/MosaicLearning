from __future__ import annotations

from datetime import datetime

from pydantic import EmailStr, Field

from app.schemas.base import Request, Response, Role


class RegisterRequest(Request):
    email: EmailStr = Field(max_length=254)
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=80)
    role: Role


class LoginRequest(Request):
    email: EmailStr
    password: str


class UserOut(Response):
    id: str
    email: str
    display_name: str
    role: Role
    created_at: datetime
